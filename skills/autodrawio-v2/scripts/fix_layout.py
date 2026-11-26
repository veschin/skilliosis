#!/usr/bin/env python3
"""Repair a hand-arranged C4 sheet after draw.io's Arrange > Layout.

Draw.io's "Arrange > Layout" pass can make two changes that need repair:

  * it pins every link to a named side of its figures: `exitX`/`exitY`/`entryX`/
    `entryY` in the edge style (with `exitDx`/`exitDy`/`entryDx`/`entryDy`,
    `exitPerimeter`/`entryPerimeter`). The sheets keep links FLOATING: with no
    side attribute draw.io picks the nearest perimeter port itself and re-picks it
    when a shape moves.
  * it shrinks a group frame onto its children, so the frame loses the inner
    padding the builder sets: `--pad` on the sides the label does not sit on,
    `--pad-label` on the side it sits on (below the lowest child by default,
    above the top child when the label was moved to the frame top).

Both are repaired in place. A frame grows outward and its children keep their
absolute position, so an arrangement stays where it stands.

Usage:
    fix_layout.py [--pad 30] [--pad-label 110] [--check] [file.drawio ...]
                  (default: all .drawio files in the working directory)

    --check   report only, write nothing; exit 1 when a sheet needs repair.

Exit codes: 0 clean or repaired, 1 --check found repairs due, 2 bad arguments.
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SIDE = re.compile(r"(?:exitX|exitY|entryX|entryY|exitDx|exitDy|entryDx|entryDy"
                  r"|exitPerimeter|entryPerimeter)=[^;\"]*;?")


def cells(diagram):
    """Vertex and edge geometry of one diagram page, by object id."""
    out = {}
    for obj in diagram.iter("object"):
        cell = obj.find("mxCell")
        geom = None if cell is None else cell.find("mxGeometry")
        if cell is None or geom is None:
            continue
        out[str(obj.get("id"))] = {"obj": obj, "cell": cell, "geom": geom,
                                   "c4": obj.get("c4Type"),
                                   "x": float(geom.get("x") or 0),
                                   "y": float(geom.get("y") or 0),
                                   "w": float(geom.get("width") or 0),
                                   "h": float(geom.get("height") or 0)}
    return out


def inspect_page(diagram, pad, pad_label):
    """Side attributes still pinned and frames off their padding, one page."""
    items = cells(diagram)
    pinned = [it for it in items.values()
              if it["cell"].get("edge") == "1" and SIDE.search(it["cell"].get("style") or "")]
    off = []
    for i, frame in items.items():
        if frame["c4"] != "ContainerScopeBoundary":
            continue
        kids = [k for k in items.values() if k["cell"].get("parent") == i]
        if not kids:
            continue
        top_label = "verticalAlign=top" in (frame["cell"].get("style") or "")
        want_top, want_bottom = (pad_label, pad) if top_label else (pad, pad_label)
        left = min(k["x"] for k in kids)
        top = min(k["y"] for k in kids)
        right = frame["w"] - max(k["x"] + k["w"] for k in kids)
        bottom = frame["h"] - max(k["y"] + k["h"] for k in kids)
        if (round(left), round(top), round(right), round(bottom)) != \
                (round(pad), round(want_top), round(pad), round(want_bottom)):
            off.append(frame["obj"].get("c4Name") or i)
    return pinned, off


def fix_page(diagram, pad, pad_label):
    """Free the links and pad the frames of one page. Returns (freed, padded)."""
    items = cells(diagram)
    freed = 0
    for it in items.values():
        cell = it["cell"]
        if cell.get("edge") != "1":
            continue
        style = cell.get("style") or ""
        clean = SIDE.sub("", style)
        if clean != style:
            cell.set("style", clean)
            freed += 1
    padded = 0
    for i, frame in items.items():
        if frame["c4"] != "ContainerScopeBoundary":
            continue
        kids = [k for k in items.values() if k["cell"].get("parent") == i]
        if not kids:
            continue
        top_label = "verticalAlign=top" in (frame["cell"].get("style") or "")
        want_top, want_bottom = (pad_label, pad) if top_label else (pad, pad_label)
        left = min(k["x"] for k in kids)
        top = min(k["y"] for k in kids)
        right = frame["w"] - max(k["x"] + k["w"] for k in kids)
        bottom = frame["h"] - max(k["y"] + k["h"] for k in kids)
        if (left, top, right, bottom) == (pad, want_top, pad, want_bottom):
            continue
        dx, dy = pad - left, want_top - top          # grow outward, children stay put
        frame["geom"].set("x", f"{frame['x'] - dx:g}")
        frame["geom"].set("y", f"{frame['y'] - dy:g}")
        frame["geom"].set("width", f"{frame['w'] + dx + pad - right:g}")
        frame["geom"].set("height", f"{frame['h'] + dy + want_bottom - bottom:g}")
        for k in kids:
            k["geom"].set("x", f"{k['x'] + dx:g}")
            k["geom"].set("y", f"{k['y'] + dy:g}")
        padded += 1
    return freed, padded


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", type=Path, help=".drawio files (default: cwd)")
    ap.add_argument("--pad", type=float, default=30.0, help="frame padding, sides without label")
    ap.add_argument("--pad-label", type=float, default=110.0, help="frame padding, label side")
    ap.add_argument("--check", action="store_true", help="report only, write nothing")
    args = ap.parse_args(argv[1:])

    paths = args.paths or sorted(Path.cwd().glob("*.drawio"))
    if not paths:
        print("no .drawio file given and none in the working directory", file=sys.stderr)
        return 2
    missed = 0
    for path in paths:
        if not path.exists():
            print(f"{path}: not found", file=sys.stderr)
            return 2
        root = ET.parse(path).getroot()
        freed = padded = 0
        reports = []
        for n, diagram in enumerate(root.iter("diagram")):
            if args.check:
                pinned, off = inspect_page(diagram, args.pad, args.pad_label)
                if pinned or off:
                    missed += 1
                    reports.append(f"  page {n + 1}: связей с привязкой к стороне "
                                   f"{len(pinned)}, рамок без отступа {len(off)}"
                                   + (": " + ", ".join(off) if off else ""))
                continue
            f, p = fix_page(diagram, args.pad, args.pad_label)
            freed, padded = freed + f, padded + p
        if args.check:
            print(f"{path.name}: " + ("требует починки" if reports else "чист"))
            for r in reports:
                print(r)
            continue
        if freed or padded:
            body = ET.tostring(root, encoding="unicode")
            path.write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n{body}')
        print(f"{path.name}: связей освобождено {freed}, рамок выровнено {padded}")
    return 1 if (args.check and missed) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
