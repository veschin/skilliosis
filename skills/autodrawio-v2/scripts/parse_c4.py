#!/usr/bin/env python3
"""parse_c4.py: .drawio XML -> content JSON (the REVERSE of build_c4.py).

Reads existing diagrams (hand-drawn or built) and emits spec-shaped JSON:
{
  "meta":    {source, pageId, sheet, app, version},
  "summary": {nodes, edges, edgesBound, edgesInferred, namesInferred,
              byType, boundaries, isolated},
  "nodes":   [{id, type, name, tech, description, parent, x, y, w, h, degree}],
  "edges":   [{id, source, target, sourceName, targetName, description, tech,
               bidirectional, dashed, trust, inferredEnds?}]
}
`type` mirrors the build spec vocabulary (person, system, external_system,
container, container_db, container_queue, container_browser, component,
*_boundary, note, image, text, shape). Unknown shapes -> "shape".
Node geometry is absolute (group offsets resolved). Edge labels are split:
"[TECH]" bracket part -> tech, the rest -> description.
TRUST: everything read verbatim from the XML is unmarked; anything the parser
derived is downgraded: edge "trust": "inferred" + "inferredEnds" (floating
endpoint resolved to the shape under it), node "trust": "inferred-name"
(icon named from the nearest text label). "trust": "bound" = both ends
attached in the source. NEVER present inferred content as fact.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------- classify

C4TYPE_MAP = {
    "Person": "person",
    "External Person": "external_person",
    "Software System": "system",
    "External Software System": "external_system",
    "Container": "container",
    "Component": "component",
    "SystemScopeBoundary": "system_boundary",
    "ContainerScopeBoundary": "container_boundary",
    "ComponentScopeBoundary": "container_boundary",
    "Relationship": "edge",
    "ContainerDiagramTitle": "title",
}

STYLE_HINTS = [
    (re.compile(r"shape=mxgraph.c4.webBrowserContainer"), "container_browser"),
    (re.compile(r"shape=cylinder3|shape=cylinder"), "container_db"),
    (re.compile(r"shape=mxgraph.c4.queueContainer"), "container_queue"),
    (re.compile(r"shape=mxgraph.c4.microservice"), "container_microservice"),
    (re.compile(r"shape=actor"), "person"),
    (re.compile(r"swimlane|shape=process"), "container_boundary"),
    (re.compile(r"shape=note"), "note"),
    (re.compile(r"shape=image"), "image"),
    (re.compile(r"shape=table;"), "legend"),
    (re.compile(r"text;"), "text"),
    (re.compile(r"ellipse"), "shape"),
]

NON_SEMANTIC = ("title", "legend", "group", "text", "note", "image", "shape",
                "system_boundary", "container_boundary")


def classify(el: ET.Element, style: str) -> str:
    c4 = el.get("c4Type")
    if c4:
        if c4 in C4TYPE_MAP:
            return C4TYPE_MAP[c4]
        return "container"  # custom placeholder c4Type (e.g. "Модуль")
    if style.split(";", 1)[0].strip() == "group":
        return "group"
    if "endArrow" in style or "elbow" in style:
        return "edge"
    for pat, t in STYLE_HINTS:
        if pat.search(style):
            return t
    return "container"  # bare rounded box: treat as generic container


# ---------------------------------------------------------------- labels

TAG_RE = re.compile(r"<[^>]+>")
BR_RE = re.compile(r"<br\s*/?>", re.I)


def strip_html(value: str) -> str:
    if not value:
        return ""
    v = BR_RE.sub("\n", value)
    v = html.unescape(v)
    v = TAG_RE.sub("", v)
    v = html.unescape(v)  # double-encoded labels (&amp;lt;b&amp;gt;)
    v = TAG_RE.sub("", v)
    return re.sub(r"[ \t]+", " ", v).strip()


def split_label(text: str) -> tuple[str, str]:
    """'Description [tech, tech]' -> (description, tech)."""
    m = re.search(r"\[([^\[\]]+)\]\s*$", text)
    if m:
        return text[: m.start()].strip(), m.group(1).strip()
    # inline [..] anywhere (placeholder labels render as "[Type: Tech]")
    return text.strip(), ""


# ---------------------------------------------------------------- parse

def decompress(text: str) -> ET.Element:
    """drawio compressed page payload -> mxGraphModel element"""
    import base64
    import urllib.parse
    import zlib
    raw = zlib.decompress(base64.b64decode(text.strip()), -15)
    return ET.fromstring(urllib.parse.unquote(raw.decode("utf-8")))


def parse_diagram(diagram: ET.Element, mxfile: ET.Element, path: Path) -> dict:
    model = diagram.find("mxGraphModel")
    if model is None and (diagram.text or "").strip():
        model = decompress(diagram.text)  # payload is the mxGraphModel itself
        if model.tag != "mxGraphModel":
            model = model.find("mxGraphModel")
    if model is None:
        raise ValueError(f"{path}: no mxGraphModel for sheet {diagram.get('name')!r}")
    root = model.find("root")

    cells: dict[str, dict] = {}

    def walk(el: ET.Element, inherited_parent: str):
        for child in el:
            if child.tag in ("object", "UserObject"):
                inner = child.find("mxCell")
                cid = child.get("id") or (inner.get("id") if inner is not None and inner.get("id") else None)
                entry = collect(cid, inner if inner is not None else child, child, inherited_parent)
                entry["holder_label"] = child.get("label") or ""
                cells[cid] = entry
                if inner is not None:
                    walk(inner, cid)
                continue
            if child.tag == "mxCell":
                cid = child.get("id")
                if cid:
                    cells[cid] = collect(cid, child, child, inherited_parent)
                walk(child, cid if child.get("vertex") == "1" or child.get("edge") == "1" else inherited_parent)

    def collect(cid, cell: ET.Element, holder: ET.Element, inherited_parent: str) -> dict:
        style = cell.get("style") or ""
        parent = cell.get("parent") or inherited_parent
        geo = cell.find("mxGeometry")
        e = {
            "id": cid,
            "cell": cell,
            "holder": holder,
            "style": style,
            "parent": parent,
            "source": cell.get("source"),
            "target": cell.get("target"),
            "value": cell.get("value") or "",
            "geo": geo,
            "labels": [],
            "float": {},
        }
        if geo is not None:
            for p in geo.findall("mxPoint"):
                a = p.get("as")
                if a in ("sourcePoint", "targetPoint"):
                    try:
                        e["float"][a[:-5]] = (float(p.get("x", 0) or 0), float(p.get("y", 0) or 0))
                    except ValueError:
                        pass
        return e

    walk(root, "0")

    # edge-label children
    for e in cells.values():
        for c in cells.values():
            if c["parent"] == e["id"] and "edgeLabel" in c["style"]:
                e["labels"].append(strip_html(c["value"]))

    # absolute geometry (accumulate group offsets)
    def abs_xy(e):
        x = y = 0
        cur = e
        while cur and cur["geo"] is not None:
            g = cur["geo"]
            rel = g.get("relative") == "1"
            if not rel:
                x += float(g.get("x", 0) or 0)
                y += float(g.get("y", 0) or 0)
            cur = cells.get(cur["parent"])
        return x, y

    nodes, edges = [], []
    for e in cells.values():
        if e["id"] in ("0", "1") or e["cell"].get("vertex") != "1":
            continue
        if "edgeLabel" in e["style"]:
            continue  # label decoration attached to an edge
        if str(e["id"]).startswith("legend-"):
            continue  # official legend table parts (build_c4 LEGEND_XML)
        holder, cell = e["holder"], e["cell"]
        ctype = classify(holder, e["style"])
        name = holder.get("c4Name") or ""
        tech = holder.get("c4Technology") or ""
        desc = holder.get("c4Description") or ""
        c4type = holder.get("c4Type") or ""
        app = holder.get("c4Application") or ""
        if not name:
            text = strip_html(e["value"]) or strip_html(e.get("holder_label", ""))
            if text:
                if ctype in ("person", "system", "external_system", "container", "component",
                             "container_db", "container_queue", "container_browser",
                             "container_microservice", "system_boundary", "container_boundary"):
                    n2, t2 = split_label(text)
                    # placeholder-style label "Name\n[Type: Tech]"
                    name = n2.split("\n")[0].strip()
                    if not tech and t2:
                        tech = re.sub(r"^.*?:\s*", "", t2)
                    elif t2:
                        desc = t2
                else:
                    name = text
        x, y = abs_xy(e)
        g = e["geo"]
        name = name or app  # boundary may keep its label in c4Application
        nodes.append({
            "id": e["id"],
            "type": ctype,
            "name": name or "(unnamed)",
            **({"c4Type": c4type} if c4type and c4type not in C4TYPE_MAP else {}),
            **({"tech": tech} if tech else {}),
            **({"description": desc} if desc else {}),
            **({"c4Application": app} if app else {}),
            "parent": e["parent"] if e["parent"] in cells and cells[e["parent"]]["cell"].get("vertex") == "1" else None,
            "x": int(x), "y": int(y),
            "w": int(float(g.get("width", 0) or 0)),
            "h": int(float(g.get("height", 0) or 0)),
        })

    # proximity linking: unnamed shapes borrow the nearest text label
    # (icon schemes: image/cylinder with value="" and a separate text node)
    texts = [n for n in nodes if n["type"] == "text" and n["name"] != "(unnamed)"]
    for n in nodes:
        if n["name"] != "(unnamed)" or n["type"] not in ("image", "container", "container_db", "person", "shape"):
            continue
        cx, cy = n["x"] + n["w"] / 2, n["y"] + n["h"] / 2
        best, bd = None, None
        for tnode in texts:
            tx, ty = tnode["x"] + tnode["w"] / 2, tnode["y"] + tnode["h"] / 2
            d = abs(tx - cx) + 1.5 * abs(ty - cy)  # prefer vertically adjacent
            if bd is None or d < bd:
                best, bd = tnode, d
        if best and bd < 400:
            n["name"] = best["name"]
            n["nameSource"] = "nearest-text"
            n["trust"] = "inferred-name"

    byid = {n["id"]: n for n in nodes}

    def hit(px, py):
        # smallest node whose bounds contain the point; a group hit drills down
        # to the smallest named non-group node inside it (icon cluster)
        best, ba = None, None
        for n in nodes:
            if n["w"] <= 0 or n["h"] <= 0:
                continue
            if n["x"] <= px <= n["x"] + n["w"] and n["y"] <= py <= n["y"] + n["h"]:
                a = n["w"] * n["h"]
                if ba is None or a < ba:
                    best, ba = n, a
        if best and best["type"] == "group":
            inner, ia = None, None
            for n in nodes:
                if n is best or n["type"] in ("group", "text") or n["name"] == "(unnamed)":
                    continue
                if n["w"] <= 0 or n["h"] <= 0:
                    continue
                if (best["x"] <= n["x"] and best["y"] <= n["y"]
                        and n["x"] + n["w"] <= best["x"] + best["w"] + 1
                        and n["y"] + n["h"] <= best["y"] + best["h"] + 1):
                    a = n["w"] * n["h"]
                    if ia is None or a < ia:
                        inner, ia = n, a
            if inner:
                inner = dict(inner)
                inner["_viaGroup"] = best["name"]
                best = inner
        return best

    for e in cells.values():
        if e["cell"].get("edge") != "1" or not (e["source"] or e["target"]):
            continue
        style = e["style"]
        text = " ".join(([strip_html(e["value"])] if e["value"] else []) + e["labels"]).strip()
        text = re.sub(r"\s+", " ", text)
        desc, tech = split_label(text)
        if not tech and not desc and text:
            desc = text
        # build_c4 puts edge labels on the Relationship object's placeholders
        holder = e["holder"]
        desc = desc or (holder.get("c4Description") or "")
        tech = tech or (holder.get("c4Technology") or "")
        bidir = "startArrow" in style and "startArrow=none" not in style
        inferred = []
        for side in ("source", "target"):
            if e.get(side):
                continue
            pt = e["float"].get(side)
            if not pt:
                continue
            hitn = hit(*pt)
            if not hitn:
                inferred.append({side: None, "at": [int(pt[0]), int(pt[1])],
                                 "how": "edge endpoint in blank space - nothing attached"})
                continue
            e[side] = hitn["id"]
            via = hitn.get("_viaGroup")
            inferred.append({
                side: hitn["name"], "at": [int(pt[0]), int(pt[1])], "kind": hitn["type"],
                "how": ("point inside group '%s'; attached to its smallest named shape" % via)
                       if via else "point falls inside this shape's bounds"})
        edges.append({
            "id": e["id"],
            "source": e["source"],
            "target": e["target"],
            "sourceName": byid.get(e["source"], {}).get("name"),
            "targetName": byid.get(e["target"], {}).get("name"),
            "trust": "inferred" if inferred else "bound",
            **({"inferredEnds": inferred} if inferred else {}),
            **({"description": desc} if desc else {}),
            **({"tech": tech} if tech else {}),
            "bidirectional": bidir,
            "dashed": "dashed=1" in style,
        })

    # boundary parent: keep only boundary-typed parents, else None
    for n in nodes:
        p = n["parent"]
        if p and byid.get(p, {}).get("type") not in ("system_boundary", "container_boundary"):
            n["parent"] = None

    degree = Counter()
    for ed in edges:
        degree[ed["source"]] += 1
        degree[ed["target"]] += 1
    for n in nodes:
        n["degree"] = degree.get(n["id"], 0)
    isolated = [n["name"] for n in nodes if n["degree"] == 0 and n["type"] not in NON_SEMANTIC]
    bytype = Counter(n["type"] for n in nodes)
    return {
        "sheet": diagram.get("name"),
        "summary": {
            "nodes": len(nodes),
            "edges": len(edges),
            "edgesBound": sum(1 for x in edges if x["trust"] == "bound"),
            "edgesInferred": sum(1 for x in edges if x["trust"] == "inferred"),
            "namesInferred": sum(1 for x in nodes if x.get("trust") == "inferred-name"),
            "byType": dict(sorted(bytype.items(), key=lambda kv: -kv[1])),
            "boundaries": [n["name"] for n in nodes if n["type"].endswith("_boundary")],
            "isolated": isolated,
        },
        "nodes": nodes,
        "edges": edges,
    }


def parse_file(path: Path) -> dict:
    """One .drawio -> dict. Single sheet: flat page dict + meta.
    Several sheets: {"meta": ..., "pages": [page, ...]} (mirrors build specs)."""
    mxfile = ET.parse(path).getroot()
    diagrams = [d for d in mxfile.findall("diagram") if d.get("name") != None or d.find("mxGraphModel") is not None]
    stem = path.name.split(".", 1)[0]
    meta = {"source": str(path), "app": mxfile.get("host"), "version": mxfile.get("version")}
    head = stem.split("_", 1)[0]
    if head.isdigit():  # Confluence-style "<pageId>_<name>" naming
        meta["pageId"] = head
    pages = [parse_diagram(d, mxfile, path) for d in diagrams]
    if not pages:
        raise ValueError(f"{path}: no sheets")
    if len(pages) == 1:
        page = pages[0]
        page["meta"] = {**meta, "sheet": page.pop("sheet")}
        return {"meta": page["meta"], "summary": page["summary"],
                "nodes": page["nodes"], "edges": page["edges"]}
    return {"meta": {**meta, "sheets": [p["sheet"] for p in pages]}, "pages": pages}


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="parse_c4", description=".drawio XML -> content JSON (reverse of build_c4)")
    parser.add_argument("--input", required=True, help="a .drawio file or a directory of them")
    parser.add_argument("--output", help="output .json file (input=file) or directory (input=dir)")
    args = parser.parse_args()
    src = Path(args.input)
    files = sorted(src.glob("*.drawio")) if src.is_dir() else [src]
    if not files:
        print(f"no .drawio files in {src}", file=sys.stderr)
        return 2
    if src.is_dir():
        out = Path(args.output or "parsed")
        out.mkdir(parents=True, exist_ok=True)
        targets = [out / (f.stem + ".json") for f in files]
    else:
        targets = [Path(args.output)] if args.output else [src.with_suffix(".json")]
    for f, dest in zip(files, targets):
        try:
            data = parse_file(f)
        except Exception as exc:
            print(f"error {f}: {exc}", file=sys.stderr)
            return 2
        dest.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        if "pages" in data:
            print(f"{dest.name}: {len(data['pages'])} pages "
                  + " ".join(f"[{p['summary']['nodes']}n/{p['summary']['edges']}e]" for p in data["pages"]))
        else:
            s = data["summary"]
            print(f"{dest.name}: nodes={s['nodes']} edges={s['edges']} "
                  f"bound={s['edgesBound']} inferred={s['edgesInferred']} namesInferred={s['namesInferred']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
