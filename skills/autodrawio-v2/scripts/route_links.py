#!/usr/bin/env python3
"""Route the links of one block: fan them out, fan them in, send solo links by free bands.

The block is the hub: the figure its links leave, or the figure they all arrive at.
Every rule of the hand layout lives here as a constant or a function - nothing else is
configured. Links stay floating (no side pins), only waypoints are written.

    route_links.py --hub NAME  file.drawio [--dry-run]    # every link of the block
    route_links.py --pair 'SRC>DST' file.drawio [--dry-run] # one link, solo rules

Rules, in the order the pass applies them:
    group_edge()  lanes and bends stay outside the group frames
    split()       a ladder holds the links whose far ends lie on one side of the hub
    slots()       slots on the hub edge: STEP apart, ordered by the far end, inside the block
    lanes()       lanes in the corridor: STEP apart from the group edge, no collinear overlap,
                  fewest crossings, fewest lanes, in-links first then far-to-near
    solo()        a link without a ladder runs in a free band and enters from the side it came by
    shift()       a row whose group edge would be cut moves away from the hub by the deficit
    verify()      what the file can be checked for: collinear overlap, bends inside a frame,
                  a lane cutting a foreign block
"""
import argparse
import itertools
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

STEP = 40            # distance between neighbour links: slots on the block, lanes in the corridor
GROUP_GAP = 40       # free space between a group edge and the nearest lane
TARGET_GAP = 40      # free space kept between the last lane and the row group edge
CORNER_PAD = 40      # smallest distance of a slot from the block's corner
ENTRY_STUB = 110     # stub a route may spend inside the target group: the frame's label band
DECL = '<?xml version="1.0" encoding="UTF-8"?>\n'
BOUNDARY = "ContainerScopeBoundary"


def fmt(v):
    return f"{v:g}"


class Sheet:
    """The .drawio file: blocks, groups, routes. World coordinates throughout."""

    def __init__(self, path):
        self.path = Path(path)
        self.root = ET.parse(self.path).getroot()
        self.items = {}
        for obj in self.root.iter("object"):
            cell = obj.find("mxCell")
            geom = None if cell is None else cell.find("mxGeometry")
            if cell is None or geom is None:
                continue
            self.items[str(obj.get("id"))] = {"cell": cell, "geom": geom, "c4": obj.get("c4Type"),
                                              "name": obj.get("c4Name") or str(obj.get("id"))}

    def box(self, nid):
        """Block box in world coordinates, frames included."""
        g = self.items[nid]["geom"]
        x, y = float(g.get("x") or 0), float(g.get("y") or 0)
        w, h = float(g.get("width") or 0), float(g.get("height") or 0)
        p, seen = self.items[nid]["cell"].get("parent") or "1", {nid}
        while p in self.items and p not in seen:
            seen.add(p)
            pg = self.items[p]["geom"]
            x, y = x + float(pg.get("x") or 0), y + float(pg.get("y") or 0)
            p = self.items[p]["cell"].get("parent") or "1"
        return (x, y, w, h)

    def centre(self, nid):
        x, y, w, h = self.box(nid)
        return (x + w / 2, y + h / 2)

    def points(self, nid):
        geom = self.items[nid]["geom"]
        array = next((a for a in geom.iter("Array") if a.get("as") == "points"), None)
        return [] if array is None else list(array.iter("mxPoint"))

    def set_points(self, nid, pts):
        geom = self.items[nid]["geom"]
        for a in list(geom):
            if a.tag == "Array" and a.get("as") == "points":
                geom.remove(a)
        array = ET.SubElement(geom, "Array", {"as": "points"})
        for x, y in pts:
            ET.SubElement(array, "mxPoint", {"x": fmt(x), "y": fmt(y)})

    def edges(self):
        out = []
        for eid, it in self.items.items():
            if it["cell"].get("edge") != "1":
                continue
            s, t = it["cell"].get("source"), it["cell"].get("target")
            if s in self.items and t in self.items:
                out.append((eid, s, t))
        return out

    def groups(self, nid):
        """Rule: the group of a block is its frame - by parenthood and by containment.

        draw.io drops the parenthood when a block is dragged out and back; the frame still
        reads as the block's group, so containment counts too."""
        x, y, w, h = self.box(nid)
        out, p, seen = [], self.items[nid]["cell"].get("parent") or "1", {nid}
        while p in self.items and p not in seen:
            seen.add(p)
            if self.items[p]["c4"] == BOUNDARY:
                out.append(p)
            p = self.items[p]["cell"].get("parent") or "1"
        for i, it in self.items.items():
            if it["c4"] != BOUNDARY or i in out:
                continue
            fx, fy, fw, fh = self.box(i)
            if fx <= x and fy <= y and x + w <= fx + fw and y + h <= fy + fh:
                out.append(i)
        return out

    def group_edge(self, nid, down):
        """Rule: lanes and bends stay outside the group - the group edge beats the block edge."""
        x, y, w, h = self.box(nid)
        frames = [self.box(g) for g in self.groups(nid)]
        if down:
            return max([y + h] + [fy + fh for _, fy, _, fh in frames])
        return min([y] + [fy for _, fy, _, _ in frames])

    def lanes_drawn(self, exclude=()):
        """Horizontal lanes already on the sheet: (x1, x2, y) of two-point routes."""
        out = []
        for eid, s, t in self.edges():
            pts = self.points(eid)
            if eid in exclude or len(pts) != 2:
                continue
            y1, y2 = float(pts[0].get("y") or 0), float(pts[1].get("y") or 0)
            if abs(y1 - y2) < 0.5:
                x1, x2 = sorted((float(pts[0].get("x") or 0), float(pts[1].get("x") or 0)))
                out.append((x1, x2, y1))
        return out


def split(sh, hub):
    """Rule: a ladder holds the links whose far ends lie on one side of the hub.

    Returns [(edge, far, kind)] with kind "out" (the hub is the source) or "in"."""
    hx, hy, hw, hh = sh.box(hub)
    links = []
    for eid, s, t in sh.edges():
        if len(sh.points(eid)) > 2:
            continue                      # a bent route is not part of a ladder
        if s == hub:
            links.append((eid, t, "out"))
        elif t == hub:
            links.append((eid, s, "in"))
    down = [e for e in links if sh.centre(e[1])[1] > hy + hh]
    up = [e for e in links if sh.centre(e[1])[1] < hy]
    return down if len(down) >= len(up) else up


def slots(sh, hub, members):
    """Rule: slots on the hub edge, STEP apart, ordered by the far end, kept in the block."""
    hx, hy, hw, hh = sh.box(hub)
    cx = hx + hw / 2
    order = sorted(range(len(members)), key=lambda i: sh.centre(members[i][1])[0])
    spread = (len(members) - 1) * STEP / 2
    out = {}
    for k, i in enumerate(order):
        want = cx - spread + k * STEP
        out[members[i][0]] = min(max(want, hx + CORNER_PAD), hx + hw - CORNER_PAD)
    return out


def lanes(sh, hub, members, at, taken):
    """Rule: lanes STEP apart from the group edge, packed, without collinear overlap.

    Fewest crossings first, then fewest lanes, then the wanted order - incoming links
    nearest the hub, outgoing ones far to near. Two links share a lane when their runs
    do not overlap.
    """
    hx, hy, hw, hh = sh.box(hub)
    cx, cy = hx + hw / 2, hy + hh / 2
    down = sh.centre(members[0][1])[1] > cy
    sign = 1 if down else -1
    edge = sh.group_edge(hub, down)
    far_edge = (min(sh.group_edge(f, False) for _, f, _ in members) if down
                else max(sh.group_edge(f, True) for _, f, _ in members))
    lane = lambda i: edge + sign * (GROUP_GAP + i * STEP)              # noqa: E731
    run = {e: tuple(sorted((at[e], sh.centre(f)[0]))) for e, f, _ in members}
    rank = {m[0]: k for k, m in enumerate(sorted(
        members, key=lambda m: (sh.centre(m[1])[0] - cx) ** 2 + (sh.centre(m[1])[1] - cy) ** 2))}
    wanted = [m[0] for m in sorted(members, key=lambda m: (0 if m[2] == "in" else 1,
                                                           rank[m[0]] if m[2] == "in"
                                                           else -rank[m[0]]))]

    def free(eid, i):
        return not any(min(run[eid][1], x2) > max(run[eid][0], x1) and abs(lane(i) - y) < 0.5
                       for x1, x2, y in taken)

    def fits(rungs, eid, i):
        return free(eid, i) and not any(
            g != eid and rungs.get(g) == i
            and min(run[eid][1], run[g][1]) > max(run[eid][0], run[g][0]) for g in rungs)

    def cuts(rungs):
        y = {e: lane(i) for e, i in rungs.items()}
        total = 0
        for e, f, _ in members:
            pendants = ((at[e], edge, y[e]), (sh.centre(f)[0], y[e], far_edge))
            for g in rungs:
                if g != e:
                    x1, x2 = run[g]
                    total += sum(1 for px, y0, y1 in pendants
                                 if x1 < px < x2 and min(y0, y1) < y[g] < max(y0, y1))
            total += sum(1 for px, y0, y1 in pendants for x1, x2, oy in taken
                         if x1 < px < x2 and min(y0, y1) < oy < max(y0, y1))
        return total

    def drift(rungs):
        got = [e for e, _ in sorted(rungs.items(), key=lambda kv: kv[1])]
        return sum(1 for i, a in enumerate(wanted) for b in wanted[i + 1:]
                   if got.index(a) > got.index(b))

    def score(rungs):
        return (cuts(rungs), len(set(rungs.values())), drift(rungs))

    best, key = None, None
    for perm in itertools.permutations(range(len(members))):   # packed rungs, every split
        rungs = {members[i][0]: perm[i] for i in range(len(members))}
        if all(fits(rungs, e, rungs[e]) for e in rungs) and (key is None or score(rungs) < key):
            best, key = rungs, score(rungs)
    if best is None:                                          # a lane is taken: step past it
        best = {}
        for eid in wanted:
            i = 0
            while not fits(best, eid, i):
                i += 1
            best[eid] = i
        key = score(best)
    for _ in range(3):                                        # swaps while they cut crossings
        improved = False
        for i, a in enumerate(wanted):
            for b in wanted[i + 1:]:
                trial = dict(best)
                trial[a], trial[b] = trial[b], trial[a]
                if all(fits(trial, e, trial[e]) for e in trial) and score(trial) < key:
                    best, key, improved = trial, score(trial), True
        if not improved:
            break
    return sign, {e: lane(i) for e, i in best.items()}, edge


def solo(sh, hub, far):
    """Rule: a link without a ladder runs in a free band and enters from the side it came by.

    Bands, in the order tried: the hub's row height (bend on the far's column), the middle of
    the far block (bend on the hub's column), under the far group, the far group's near edge.
    A band scores by bends that fall inside a foreign frame or hug one closer than GROUP_GAP,
    and by the lanes it cuts.
    """
    hx, hy, hw, hh = sh.box(hub)
    fx, fy, fw, fh = sh.box(far)
    cx, cy = hx + hw / 2, hy + hh / 2
    fcx, fcy = fx + fw / 2, fy + fh / 2
    down = fcy > cy
    groups = [sh.box(g) for g in sh.groups(far)]
    top = min([fy] + [gy for _, gy, _, _ in groups])
    bottom = max([fy + fh] + [gy + gh for _, gy, _, gh in groups])
    frames = [sh.box(i) for i, it in sh.items.items() if it["c4"] == BOUNDARY]
    taken = sh.lanes_drawn()
    # rule: the link enters the target at the target's own level when that band is free,
    # otherwise it leaves the hub at the hub's row height, otherwise it goes under the row
    bands = [(fcy, [cx]), (cy, [fcx]), (bottom + GROUP_GAP, [cx, fcx]),
             (top - GROUP_GAP, [cx, fcx])] if down else \
            [(fcy, [cx]), (cy, [fcx]), (top - GROUP_GAP, [cx, fcx]),
             (bottom + GROUP_GAP, [cx, fcx])]
    def inside(segs, stub_of=None):
        """Rule: a route may cross a frame only as a stub at its ends (the label band)."""
        over = 0
        for seg in segs:
            (x1, y1), (x2, y2) = seg
            for i, it in sh.items.items():
                if it["c4"] != BOUNDARY:
                    continue
                gx, gy, gw, gh = sh.box(i)
                if abs(y2 - y1) < 0.5:                       # a horizontal run
                    if not gy - 0.5 < y1 < gy + gh + 0.5:
                        continue
                    length = min(max(x1, x2), gx + gw) - max(min(x1, x2), gx)
                else:                                        # a vertical leg
                    if not gx - 0.5 < x1 < gx + gw + 0.5:
                        continue
                    length = min(max(y1, y2), gy + gh) - max(min(y1, y2), gy)
                stub = stub_of(i) if stub_of else 0
                over += max(0.0, length - stub)
        return over

    best = None
    for order, (y, columns) in enumerate(bands):
        pts = [(col, y) for col in columns]
        bends, hugs = 0, 0
        for px, py in pts:                       # a bend inside a frame or hugging one
            for gx, gy, gw, gh in frames:
                if gx < px < gx + gw and gy < py < gy + gh:
                    bends += 2
                elif gx - GROUP_GAP < px < gx + gw + GROUP_GAP \
                        and gy - GROUP_GAP < py < gy + gh + GROUP_GAP:
                    hugs += 1
        end = (fcx, fy) if y < fy else (fcx, fy + fh) if y > fy + fh else \
              (fx if cx < fx else fx + fw, y)          # the target edge facing the band
        segs = [((cx, cy), pts[0])] + list(zip(pts, pts[1:])) + [(pts[-1], end)]
        hub_groups, far_groups = set(sh.groups(hub)), set(sh.groups(far))
        through = (inside(segs[:1], lambda i: 1e6 if i in hub_groups else 0)
                   + inside(segs[1:-1])
                   + inside(segs[-1:], lambda i: ENTRY_STUB if i in far_groups else 0)) / 100
        x1, x2 = sorted((pts[0][0], pts[-1][0]))
        cuts = sum(1 for u1, u2, uy in taken
                   if abs(uy - y) < 0.5 and min(x2, u2) > max(x1, u1))
        key = (bends, through, hugs, cuts, order)
        if best is None or key < best[0]:
            best = (key, pts)
    return best[1]


def shift(sh, hub, down, lane_of, members):
    """Rule: a row whose group edge would be cut moves away from the hub by the deficit."""
    moved = {}
    if not down:
        return moved
    for eid, f, _ in members:
        need = lane_of[eid] + TARGET_GAP - sh.group_edge(f, False)
        for g in sh.groups(f):
            moved[g] = max(moved.get(g, 0.0), need)
    return moved


def verify(sh, routes):
    """Rule check from the file: collinear overlap, a bend inside a frame, a lane through a block."""
    bad = []
    lanes = []
    for e, pts in routes.items():
        if len(pts) >= 2 and len({round(p[1]) for p in pts}) == 1:
            x1, x2 = sorted((pts[0][0], pts[-1][0]))
            lanes.append((x1, x2, pts[0][1], e))
    for (x1, x2, y, e), (u1, u2, u, o) in itertools.combinations(lanes, 2):
        if abs(y - u) < 0.5 and min(x2, u2) > max(x1, u1):
            bad.append(f"коллинеарное наложение: {e} и {o} на y={fmt(y)}")
    for e, pts in routes.items():
        s, t = [x for x in sh.edges() if x[0] == e][0][1:]
        for px, py in pts:
            for i, it in sh.items.items():
                if it["c4"] == BOUNDARY:
                    gx, gy, gw, gh = sh.box(i)
                    if gx < px < gx + gw and gy < py < gy + gh:
                        bad.append(f"сгиб связи {e} внутри рамки {it['name']}")
        if len(pts) >= 2:
            x1, x2 = sorted((pts[0][0], pts[-1][0]))
            y = pts[0][1]
            for i, it in sh.items.items():
                if it["c4"] == BOUNDARY or i in (s, t):
                    continue
                bx, by, bw, bh = sh.box(i)
                if min(x2, bx + bw) > max(x1, bx) and by + 4 < y < by + bh - 4 \
                        and not (bx - 2 <= x1 and x2 <= bx + bw):
                    bad.append(f"пробег связи {e} идёт сквозь блок {it['name']}")
    return bad


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("--hub", help="the block whose links are laid")
    ap.add_argument("--pair", help="one link, SRC>DST")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv[1:])
    sh = Sheet(a.path)
    names = {it["name"]: i for i, it in sh.items.items()}
    if a.pair:
        src, dst = [q.strip() for q in a.pair.split(">")]
        s, t = names.get(src, src), names.get(dst, dst)
        found = [(eid, "out") for eid, u, v in sh.edges() if u == s and v == t] or \
                [(eid, "in") for eid, u, v in sh.edges() if u == t and v == s]
        if not found:
            print("такой связи нет", file=sys.stderr)
            return 2
        hub, far = (s, t) if found[0][1] == "out" else (t, s)
        members = [(found[0][0], far, found[0][1])]
    else:
        hub = names.get(a.hub, a.hub)
        if hub not in sh.items:
            print(f"нет блока {a.hub}", file=sys.stderr)
            return 2
        members = split(sh, hub)
    if not members:
        print("связей для раскладки нет", file=sys.stderr)
        return 1
    if len(members) == 1:
        route = {members[0][0]: solo(sh, hub, members[0][1])}
        moved = {}
    else:
        at = slots(sh, hub, members)
        taken = sh.lanes_drawn(exclude={e for e, _, _ in members})
        down, lane_of, edge = lanes(sh, hub, members, at, taken)
        route = {}
        for eid, f, kind in members:
            slot = at[eid]
            if abs(sh.centre(f)[0] - slot) <= STEP:
                # rule: a target standing under its own slot takes a straight drop, no run
                drop = sh.group_edge(f, False) - TARGET_GAP
                route[eid] = [(slot, drop), (slot, drop)]
                continue
            first, second = (slot, lane_of[eid]), (sh.centre(f)[0], lane_of[eid])
            route[eid] = [first, second] if kind == "out" else [second, first]
        moved = shift(sh, hub, down, lane_of, members)
    for eid, pts in route.items():
        print(f"  {sh.items[eid]['name']}: {[(round(x), round(y)) for x, y in pts]}")
    for g, d in moved.items():
        print(f"  рамка {sh.items[g]['name']}: сдвиг от блока {d:.0f}" if d > 0
              else f"  рамка {sh.items[g]['name']}: стоит на месте")
    bad = verify(sh, route)
    for line in bad:
        print(f"  ! {line}")
    if a.dry_run:
        print("(примерка, файл не тронут)")
        return 0
    for eid, pts in route.items():
        sh.set_points(eid, pts)
    for g, d in moved.items():
        if d <= 0:
            continue
        gx, gy, _, _ = sh.box(g)
        sh.items[g]["geom"].set("y", fmt(float(sh.items[g]["geom"].get("y") or 0) + d))
        inner = {i for i, it in sh.items.items()
                 if (it["cell"].get("parent") or "1") == g}
        for eid, s, t in sh.edges():
            if eid in route or not inner & {s, t}:
                continue
            for pt in sh.points(eid):
                pt.set("y", fmt(float(pt.get("y") or 0) + d))
    sh.path.write_text(DECL + ET.tostring(sh.root, encoding="unicode"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
