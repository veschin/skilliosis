#!/usr/bin/env python3
"""build_c4.py: content spec (JSON) -> .drawio XML on the OFFICIAL drawio C4 templates.

The agent writes CONTENT only (graph-spec JSON). This script emits the diagram.
Templates are adapted from the draw.io built-in C4 library (Sidebar-C4.js,
draw.io v30.0.4): styles, sizes, connection points and placeholder labels
(`c4Name`/`c4Type`/`c4Technology`/`c4Description` on `<object placeholders="1">`).
Shapes render and edit exactly like ones dragged from the C4 palette.

Spec shapes:
  single page  : {title?, subtitle?, legend?, nodes[], edges[]}
  multi page   : {"pages": [ <single-page spec>, ... ]}  -> one .drawio with N pages

Node fields: id?, type, name, tech? (containers/components), description?,
parent? (boundaries only), width?/height? (size override), row? (layer index).

Commands:
  build   --spec spec.json --output out.drawio   (validates; exit 1 = issues)
  suggest --spec spec.json                        (propose edges for approval)

Exit codes: 0 = ok, 1 = diagram issues, 2 = spec/usage errors.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


class DiagramError(ValueError):
    pass


# ---------------------------------------------------------------------------
# Adapted from Sidebar-C4.js in draw.io v30.0.4 for JSON-driven diagram
# generation, including changed sizes, styles, and labels.
# https://github.com/jgraph/drawio/blob/v30.0.4/src/main/webapp/js/diagramly/sidebar/Sidebar-C4.js
# Copyright (c) 2020-2025, JGraph Holdings Ltd
# Copyright (c) 2020-2025, draw.io AG
# Upstream license: Apache License 2.0 (../LICENSE.drawio).
# ---------------------------------------------------------------------------

PTS12 = "points=[[0.25,0,0],[0.5,0,0],[0.75,0,0],[1,0.25,0],[1,0.5,0],[1,0.75,0],[0.75,1,0],[0.5,1,0],[0.25,1,0],[0,0.75,0],[0,0.5,0],[0,0.25,0]];"
PTS8 = "points=[[0.5,0,0],[1,0.25,0],[1,0.5,0],[1,0.75,0],[0.5,1,0],[0,0.75,0],[0,0.5,0],[0,0.25,0]];"

# Boundary template: official style (Sidebar-C4.js) with deliberate deviations
# for readability: fillColor=#FFFFFF (overridable via spec `fill`) and
# strokeWidth=2 (thicker contour).
BOUNDARY_FILL = "#FFFFFF"
BOUNDARY_STYLE = (
    "rounded=1;fontSize=15;whiteSpace=wrap;html=1;dashed=1;arcSize=20;"
    f"fillColor={BOUNDARY_FILL};strokeColor=#666666;fontColor=#333333;labelBackgroundColor=none;"
    "align=left;verticalAlign=bottom;labelBorderColor=none;spacingTop=0;spacing=10;"
    "dashPattern=8 4;metaEdit=1;rotatable=0;perimeter=rectanglePerimeter;noLabel=0;"
    "labelPadding=0;allowArrows=0;connectable=0;expand=0;recursiveResize=0;editable=1;"
    "pointerEvents=0;absoluteArcSize=1;strokeWidth=2;" + PTS12
)

TITLE_STYLE = (
    "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=top;"
    "whiteSpace=wrap;rounded=0;metaEdit=1;allowArrows=0;resizable=1;rotatable=0;"
    "connectable=0;recursiveResize=0;expand=0;pointerEvents=0;fontSize=15;" + PTS12
)

EDGE_STYLE = (
    "endArrow=blockThin;html=1;fontSize=13;fontColor=#404040;strokeWidth=2;endFill=1;"
    "strokeColor=#828282;elbow=vertical;metaEdit=1;endSize=14;startSize=14;"
    "jumpStyle=arc;jumpSize=16;rounded=0;edgeStyle=orthogonalEdgeStyle;"
)

L_NAME = '<font style="font-size: 20px"><b>%c4Name%</b></font>'
L_NAME_LEFT = '<font style="font-size: 20px"><b><div style="text-align: left">%c4Name%</div></b></font>'


def _shape_labels(type_tech: str, desc_color: str | None) -> tuple[str, str]:
    """(full, compact) label templates. desc_color None -> component style."""
    if desc_color is None:
        desc = '<div><font style="font-size: 14px">%c4Description%</font></div>'
    else:
        desc = ('<div><font style="font-size: 14px">'
                f'<font color="{desc_color}">%c4Description%</font></font></div>')
    return (f"{L_NAME}<div>[{type_tech}]</div><br>{desc}",
            f"{L_NAME}<div>[{type_tech}]</div>")


# spec type -> official template: style / size / c4Type / tech allowed / labels.
SHAPES: dict[str, dict] = {
    "person": {
        "style": "html=1;fontSize=15;dashed=0;whiteSpace=wrap;fillColor=#083F75;"
                 "strokeColor=#06315C;fontColor=#ffffff;shape=mxgraph.c4.person2;"
                 "align=center;metaEdit=1;points=[[0.5,0,0],[1,0.5,0],[1,0.75,0],"
                 "[0.75,1,0],[0.5,1,0],[0.25,1,0],[0,0.75,0],[0,0.5,0]];resizable=0;",
        "size": (200, 180), "c4Type": "Person", "tech": False,
        "labels": _shape_labels("%c4Type%", "#cccccc"),
    },
    "external_person": {
        "style": "html=1;fontSize=15;dashed=0;whiteSpace=wrap;fillColor=#6C6477;"
                 "strokeColor=#4D4D4D;fontColor=#ffffff;shape=mxgraph.c4.person2;"
                 "align=center;metaEdit=1;points=[[0.5,0,0],[1,0.5,0],[1,0.75,0],"
                 "[0.75,1,0],[0.5,1,0],[0.25,1,0],[0,0.75,0],[0,0.5,0]];resizable=0;",
        "size": (200, 180), "c4Type": "Person", "tech": False,
        "labels": _shape_labels("%c4Type%", "#cccccc"),
    },
    "system": {
        "style": "rounded=1;whiteSpace=wrap;html=1;labelBackgroundColor=none;"
                 "fillColor=#1061B0;fontColor=#ffffff;align=center;arcSize=10;"
                 "strokeColor=#0D5091;metaEdit=1;resizable=0;" + PTS12,
        "size": (240, 120), "c4Type": "Software System", "tech": False,
        "labels": _shape_labels("%c4Type%", "#cccccc"),
    },
    "external_system": {
        "style": "rounded=1;whiteSpace=wrap;html=1;labelBackgroundColor=none;"
                 "fillColor=#8C8496;fontColor=#ffffff;align=center;arcSize=10;"
                 "strokeColor=#736782;metaEdit=1;resizable=0;" + PTS12,
        "size": (240, 120), "c4Type": "Software System", "tech": False,
        "labels": _shape_labels("%c4Type%", "#cccccc"),
    },
    "container": {
        "style": "rounded=1;whiteSpace=wrap;html=1;fontSize=15;labelBackgroundColor=none;"
                 "fillColor=#23A2D9;fontColor=#ffffff;align=center;arcSize=10;"
                 "strokeColor=#0E7DAD;metaEdit=1;resizable=0;" + PTS12,
        "size": (240, 120), "c4Type": "Container", "tech": True,
        "labels": _shape_labels("%c4Type%: %c4Technology%", "#E6E6E6"),
    },
    "container_db": {
        "style": "shape=cylinder3;size=15;whiteSpace=wrap;html=1;boundedLbl=1;rounded=0;"
                 "labelBackgroundColor=none;fillColor=#23A2D9;fontSize=15;fontColor=#ffffff;"
                 "align=center;strokeColor=#0E7DAD;metaEdit=1;" + PTS8 + "resizable=0;",
        "size": (240, 120), "c4Type": "Container", "tech": True,
        "labels": _shape_labels("%c4Type%:&nbsp;%c4Technology%", "#E6E6E6"),
    },
    "container_queue": {
        "style": "shape=cylinder3;size=15;direction=south;whiteSpace=wrap;html=1;"
                 "boundedLbl=1;rounded=0;labelBackgroundColor=none;fillColor=#23A2D9;"
                 "fontSize=15;fontColor=#ffffff;align=center;strokeColor=#0E7DAD;"
                 "metaEdit=1;" + PTS8 + "resizable=0;",
        "size": (240, 120), "c4Type": "Container", "tech": True,
        "labels": _shape_labels("%c4Type%:&nbsp;%c4Technology%", "#E6E6E6"),
    },
    "container_microservice": {
        "style": "shape=hexagon;size=50;perimeter=hexagonPerimeter2;whiteSpace=wrap;html=1;"
                 "fixedSize=1;rounded=1;labelBackgroundColor=none;fillColor=#23A2D9;"
                 "fontSize=15;fontColor=#ffffff;align=center;strokeColor=#0E7DAD;"
                 "metaEdit=1;" + PTS8 + "resizable=0;",
        "size": (200, 170), "c4Type": "Container", "tech": True,
        "labels": _shape_labels("%c4Type%:&nbsp;%c4Technology%", "#E6E6E6"),
    },
    "container_browser": {
        "style": "shape=mxgraph.c4.webBrowserContainer2;whiteSpace=wrap;html=1;"
                 "boundedLbl=1;rounded=0;labelBackgroundColor=none;strokeColor=#118ACD;"
                 "fillColor=#23A2D9;strokeColor=#0E7DAD;strokeColor2=#0E7DAD;fontSize=15;"
                 "fontColor=#ffffff;align=center;metaEdit=1;" + PTS8 + "resizable=0;",
        "size": (240, 160), "c4Type": "Container", "tech": True,
        "labels": _shape_labels("%c4Type%:&nbsp;%c4Technology%", "#E6E6E6"),
    },
    "component": {
        "style": "rounded=1;whiteSpace=wrap;html=1;labelBackgroundColor=none;"
                 "fillColor=#63BEF2;fontColor=#ffffff;align=center;arcSize=6;"
                 "strokeColor=#2086C9;metaEdit=1;resizable=0;" + PTS12,
        "size": (240, 120), "c4Type": "Component", "tech": True,
        "labels": _shape_labels("%c4Type%: %c4Technology%", None),
    },
}

BOUNDARY_TYPES = {
    "system_boundary": {"c4Type": "SystemScopeBoundary", "c4Application": "Software System"},
    "container_boundary": {"c4Type": "ContainerScopeBoundary", "c4Application": "Container"},
}
BOUNDARY_LABEL = L_NAME_LEFT + '<div style="text-align: left">[%c4Application%]</div>'
BOUNDARY_MIN = (240, 210)
BOUNDARY_EXTRA_H = 20   # extra boundary height so labels never clip

TITLE_C4TYPE = "ContainerDiagramTitle"
TITLE_LABEL_FULL = L_NAME_LEFT + '<div style="text-align: left">%c4Description%</div>'
TITLE_LABEL_COMPACT = L_NAME_LEFT

EDGE_LABEL_FULL = ('<div style="text-align: left">'
                   '<div style="text-align: center"><b>%c4Description%</b></div>'
                   '<div style="text-align: center">[%c4Technology%]</div></div>')
EDGE_LABEL_DESC = ('<div style="text-align: left">'
                   '<div style="text-align: center"><b>%c4Description%</b></div></div>')
EDGE_LABEL_TECH = ('<div style="text-align: left">'
                   '<div style="text-align: center">[%c4Technology%]</div></div>')

# Official C4 legend (palette "Legend" data entry, drawio 30.0.4) - verbatim:
# colored swatch per row (fillColor), partialRectangle cells, alternateBounds.
_LEGEND_ROWS = [
    ("Person", "#083F75"), ("Software System", "#1061B0"), ("Container", "#23A2D9"),
    ("Component", "#63BEF2"), ("External Person", "#6C6477"),
    ("External Software System", "#8C8496"),
]


def _legend_xml() -> str:
    parts = [
        '<mxCell id="legend-table" value="Legend" style="shape=table;startSize=30;'
        'container=1;collapsible=0;childLayout=tableLayout;fontSize=20;align=left;'
        'verticalAlign=top;fillColor=none;strokeColor=none;fontColor=#4D4D4D;'
        'fontStyle=1;spacingLeft=6;spacing=0;resizable=0;" vertex="1" parent="1">'
        '<mxGeometry width="180" height="210" as="geometry"/></mxCell>'
    ]
    for i, (label, color) in enumerate(_LEGEND_ROWS):
        y = 30 * (i + 1)
        parts.append(
            f'<mxCell id="legend-row{i}" value="" style="shape=tableRow;horizontal=0;'
            f'startSize=0;swimlaneHead=0;swimlaneBody=0;strokeColor=inherit;top=0;left=0;'
            f'bottom=0;right=0;collapsible=0;dropTarget=0;fillColor=none;'
            f'points=[[0,0.5],[1,0.5]];portConstraint=eastwest;fontSize=15;" vertex="1" '
            f'parent="legend-table">'
            f'<mxGeometry y="{y}" width="180" height="30" as="geometry"/></mxCell>'
            f'<mxCell id="legend-cell{i}" value="{label}" style="shape=partialRectangle;html=1;'
            f'whiteSpace=wrap;connectable=0;strokeColor=inherit;overflow=hidden;'
            f'fillColor={color};top=0;left=0;bottom=0;right=0;pointerEvents=1;fontSize=15;'
            f'align=left;fontColor=#FFFFFF;gradientColor=none;spacingLeft=10;spacingRight=4;" '
            f'vertex="1" parent="legend-row{i}">'
            f'<mxGeometry width="180" height="30" as="geometry">'
            f'<mxRectangle width="180" height="30" as="alternateBounds"/></mxGeometry></mxCell>')
    return "".join(parts)


LEGEND_XML = _legend_xml()

COMMON_FIELDS = {"id", "type", "parent", "width", "height", "name", "row", "side"}
NON_CONNECTABLE = {"title", "legend"}
ALL_TYPES = set(SHAPES) | set(BOUNDARY_TYPES) | NON_CONNECTABLE

GAP_X = 24           # horizontal gap between siblings inside boundaries
GAP_Y = 50           # vertical gap between rows inside boundaries
TOP_GAP = 80         # grid gap at top level
PAD = 30            # boundary inner padding (top/left/right)
BOTTOM_PAD = 60     # extra boundary bottom padding for its label
TITLE_H = 50        # vertical space reserved for the auto title
SIDE_PAD = 80       # gap between content edge and `side`-placed nodes


# ---------------------------------------------------------------------------
# spec loading and validation
# ---------------------------------------------------------------------------

def load_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise DiagramError(f"Cannot read JSON {path}: {exc}") from exc


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", str(text).strip().lower()).strip("-")
    return slug or "node"


def unique_id(base: str, taken: set[str]) -> str:
    candidate, n = base, 2
    while candidate in taken:
        candidate, n = f"{base}-{n}", n + 1
    taken.add(candidate)
    return candidate


def _check_one_node(node: dict) -> None:
    ntype = str(node.get("type") or "")
    if ntype not in ALL_TYPES:
        raise DiagramError(f"unknown type {ntype!r}; valid: {', '.join(sorted(ALL_TYPES))}")
    allowed = set(COMMON_FIELDS)
    if ntype in SHAPES:
        allowed.add("description")
        allowed.add("fill")
        allowed.add("stroke")
        allowed.add("stroke_width")
        if SHAPES[ntype]["tech"]:
            allowed.add("tech")
    elif ntype in BOUNDARY_TYPES:
        allowed.add("fill")
    elif ntype == "title":
        allowed.add("description")
    unknown = set(node) - allowed
    if unknown:
        raise DiagramError(f"node {node.get('id')!r} ({ntype}): unknown fields "
                           f"{sorted(unknown)}; allowed: {sorted(allowed)}")
    if not node.get("name"):
        raise DiagramError(f"node {node.get('id')!r} ({ntype}): 'name' is required")
    if "row" in node and not isinstance(node["row"], (int, float)):
        raise DiagramError(f"node {node.get('id')!r} ({ntype}): 'row' must be a number")
    if "side" in node:
        if node.get("parent"):
            raise DiagramError(f"node {node.get('id')!r}: 'side' only on top-level nodes (no parent)")
        if node["side"] not in ("left", "right"):
            raise DiagramError(f"node {node.get('id')!r}: 'side' must be 'left' or 'right'")


def check_spec(spec: dict) -> list[dict]:
    """Validate and normalize; returns the node list (auto title/legend added)."""
    if not isinstance(spec, dict):
        raise DiagramError("spec must be a JSON object")
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise DiagramError("spec.nodes and spec.edges must be lists")
    for node in nodes:
        if not isinstance(node, dict):
            raise DiagramError(f"node entry must be an object: {node!r}")
        _check_one_node(node)

    taken: set[str] = set()
    for node in nodes:
        if not node.get("id"):
            node["id"] = slugify(node["name"])
        node_id = str(node["id"])
        if node_id in taken:
            raise DiagramError(f"duplicate node id '{node_id}'")
        taken.add(node_id)

    by_id = {str(n["id"]): n for n in nodes}

    for node in nodes:
        parent = node.get("parent")
        if parent is None:
            continue
        parent = str(parent)
        if parent not in by_id:
            raise DiagramError(f"node '{node['id']}': unknown parent '{parent}'")
        if by_id[parent].get("type") not in BOUNDARY_TYPES:
            raise DiagramError(f"node '{node['id']}': parent '{parent}' is "
                               f"{by_id[parent].get('type')!r}, must be a boundary")
        seen, cursor = {str(node["id"])}, parent
        while cursor is not None:
            if cursor in seen:
                raise DiagramError(f"parent cycle at '{cursor}'")
            seen.add(cursor)
            cursor_node = by_id.get(cursor)
            cursor = str(cursor_node["parent"]) if cursor_node and cursor_node.get("parent") else None

    for ntype in NON_CONNECTABLE:
        count = sum(1 for n in nodes if n.get("type") == ntype)
        if count > 1:
            raise DiagramError(f"at most one '{ntype}' node allowed (got {count})")

    for index, edge in enumerate(edges, start=1):
        if not isinstance(edge, dict):
            raise DiagramError(f"edge #{index} must be an object")
        unknown = set(edge) - {"source", "target", "description", "tech", "arrow",
                               "style_extra"}
        if "style_extra" in edge and not isinstance(edge["style_extra"], str):
            raise DiagramError(f"edge #{index}: 'style_extra' must be a string")
        if unknown:
            raise DiagramError(f"edge #{index}: unknown fields {sorted(unknown)}")
        for key in ("source", "target"):
            ref = str(edge.get(key, ""))
            if ref not in by_id:
                raise DiagramError(f"edge #{index}: unknown {key} '{edge.get(key)}'")
            if by_id[ref].get("type") in NON_CONNECTABLE:
                raise DiagramError(f"edge #{index}: cannot connect to '{ref}' "
                                   f"({'/'.join(sorted(NON_CONNECTABLE))} are not connectable)")

    if spec.get("title") and not any(n.get("type") == "title" for n in nodes):
        nodes = [{"id": unique_id("title", taken), "type": "title",
                  "name": str(spec["title"]),
                  **({"description": str(spec["subtitle"])} if spec.get("subtitle") else {})},
                 *nodes]
    if spec.get("legend") and not any(n.get("type") == "legend" for n in nodes):
        nodes = [*nodes, {"id": "legend", "type": "legend", "name": "Legend"}]
    return nodes


# ---------------------------------------------------------------------------
# label / object construction
# ---------------------------------------------------------------------------

def node_label(node: dict) -> tuple[str, dict]:
    """(label HTML, placeholder attrs) for a spec node, per official templates."""
    ntype = node["type"]
    attrs: dict[str, str] = {"c4Name": str(node["name"])}
    desc = node.get("description")
    if ntype == "legend":
        return "", {}
    if ntype in SHAPES:
        shape = SHAPES[ntype]
        attrs["c4Type"] = shape["c4Type"]
        if shape["tech"] and node.get("tech"):
            attrs["c4Technology"] = str(node["tech"])
        if desc:
            attrs["c4Description"] = str(desc)
        full, compact = shape["labels"]
        if shape["tech"] and not node.get("tech"):
            # container without tech: drop the technology placeholder from the label
            full = full.replace(": %c4Technology%", "").replace(":&nbsp;%c4Technology%", "")
            compact = compact.replace(": %c4Technology%", "").replace(":&nbsp;%c4Technology%", "")
        return (full if desc else compact), attrs
    if ntype in BOUNDARY_TYPES:
        attrs.update(c4Type=BOUNDARY_TYPES[ntype]["c4Type"],
                     c4Application=BOUNDARY_TYPES[ntype]["c4Application"])
        return BOUNDARY_LABEL, attrs
    attrs["c4Type"] = TITLE_C4TYPE
    if desc:
        attrs["c4Description"] = str(desc)
        return TITLE_LABEL_FULL, attrs
    return TITLE_LABEL_COMPACT, attrs


def edge_label(edge: dict) -> tuple[str, dict]:
    attrs = {"c4Type": "Relationship"}
    desc, tech = edge.get("description"), edge.get("tech")
    if desc:
        attrs["c4Description"] = str(desc)
    if tech:
        attrs["c4Technology"] = str(tech)
    if desc and tech:
        return EDGE_LABEL_FULL, attrs
    if desc:
        return EDGE_LABEL_DESC, attrs
    if tech:
        return EDGE_LABEL_TECH, attrs
    return "", attrs


def fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:.2f}".rstrip("0").rstrip(".")


def node_size(node: dict) -> tuple[float, float]:
    ntype = node["type"]
    if ntype in BOUNDARY_TYPES:
        return BOUNDARY_MIN
    if ntype == "title":
        return (260, 40)
    if ntype == "legend":
        return (180, 210)
    width, height = SHAPES[ntype]["size"]
    return float(node.get("width", width)), float(node.get("height", height))


def node_style(node: dict) -> str:
    ntype = node["type"]
    if ntype in SHAPES:
        style = SHAPES[ntype]["style"]
        if node.get("fill"):
            # highlight override: custom fill + black text
            style = style.replace("fillColor=#23A2D9;", f"fillColor={node['fill']};")
            style = style.replace("fontColor=#ffffff;", "fontColor=#000000;")
        if node.get("stroke"):
            # outline override: the shape keeps its fill, only its contour takes the colour
            style = style.replace("strokeColor=#" + style.split("strokeColor=#")[1][:6] + ";",
                                  f"strokeColor={node['stroke']};", 1)
            style += f"strokeWidth={node.get('stroke_width', 3)};"
        return style
    if ntype in BOUNDARY_TYPES:
        if node.get("fill"):
            return BOUNDARY_STYLE.replace(f"fillColor={BOUNDARY_FILL};",
                                          f"fillColor={node['fill']};")
        return BOUNDARY_STYLE
    if ntype == "title":
        return TITLE_STYLE
    raise DiagramError("legend node has no style (static template)")


# ---------------------------------------------------------------------------
# dumb deterministic grid layout (no engine - arrange manually in drawio)
# ---------------------------------------------------------------------------

def _rows_of(items: list[dict]) -> list[list[dict]]:
    """Rows of siblings. If ANY sibling carries an explicit `row` (layer index):
    one row per distinct row value (ascending, then id) - explicit LAYER ORDER.
    Otherwise a row-major sqrt grid. Browsers (container_browser) always sort
    FIRST so frontends sit at the top of a group; the rest follow by id."""
    def sort_key(n: dict):
        return (0 if n.get("type") == "container_browser" else 1, str(n["id"]))
    if any(it.get("row") is not None for it in items):
        groups: dict[int, list[dict]] = {}
        for it in items:
            groups.setdefault(int(it["row"]) if it.get("row") is not None else 10**9, []).append(it)
        return [sorted(groups[k], key=sort_key) for k in sorted(groups)]
    ordered = sorted(items, key=sort_key)
    cols = max(1, math.ceil(math.sqrt(len(ordered))))
    return [ordered[i:i + cols] for i in range(0, len(ordered), cols)]


def _rows_extent(rows: list[list[dict]], sizes: dict[str, tuple[float, float]],
                 gap: float) -> tuple[list[float], list[float]]:
    row_h = [max(sizes[str(it["id"])][1] for it in row) for row in rows]
    row_w = [sum(sizes[str(it["id"])][0] for it in row) + gap * (len(row) - 1)
             for row in rows]
    return row_h, row_w


def layout(nodes: list[dict], edges: list[dict] | None = None) -> dict[str, tuple[float, float, float, float]]:
    """id -> (x, y, w, h) absolute. Boundary sizes bottom-up, positions top-down
    (children become parent-relative at emit). Rows with an explicit `row` field
    are stacked in order and centered - LAYER ORDER. Top-level nodes with
    `side: left|right` (external integrations) are placed OUTSIDE the content,
    vertically centered on their edge-connected neighbors (or content middle)."""
    edges = edges or []
    children: dict[str, list[dict]] = {}
    for node in sorted(nodes, key=lambda n: str(n["id"])):
        children.setdefault(str(node["parent"]) if node.get("parent") else "", []).append(node)
    boxes: dict[str, tuple[float, float, float, float]] = {}
    memo: dict[str, tuple[float, float]] = {}

    def measure(node: dict) -> tuple[float, float]:
        if str(node["id"]) in memo:
            return memo[str(node["id"])]
        if node["type"] in BOUNDARY_TYPES:
            kids = children.get(str(node["id"]), [])
            rows = _rows_of(kids)
            sizes = {str(k["id"]): measure(k) for k in kids}
            row_h, row_w = _rows_extent(rows, sizes, GAP_X)
            width = max(BOUNDARY_MIN[0], 2 * PAD + (max(row_w) if row_w else 0))
            height = max(BOUNDARY_MIN[1],
                         PAD + sum(row_h) + GAP_Y * (len(row_h) - 1) + PAD + BOTTOM_PAD
                         + BOUNDARY_EXTRA_H)
            memo[str(node["id"])] = (width, height)
            return width, height
        memo[str(node["id"])] = node_size(node)
        return memo[str(node["id"])]

    def place(node: dict, x: float, y: float) -> None:
        if node["type"] in BOUNDARY_TYPES:
            kids = children.get(str(node["id"]), [])
            rows = _rows_of(kids)
            sizes = {str(k["id"]): measure(k) for k in kids}
            row_h, row_w = _rows_extent(rows, sizes, GAP_X)
            content_w = max(row_w) if row_w else 0.0
            cursor_y = y + PAD
            for index, row in enumerate(rows):
                cursor_x = x + PAD  # left-aligned rows, no centering
                for item in row:
                    place(item, cursor_x, cursor_y)
                    cursor_x += sizes[str(item["id"])][0] + GAP_X
                cursor_y += row_h[index] + GAP_Y
            boxes[node["id"]] = (x, y,
                                 max(BOUNDARY_MIN[0], 2 * PAD + content_w),
                                 max(BOUNDARY_MIN[1], cursor_y - y - GAP_Y + PAD + BOTTOM_PAD
                                     + BOUNDARY_EXTRA_H))
            return
        width, height = node_size(node)
        boxes[node["id"]] = (x, y, width, height)

    top = [n for n in children.get("", []) if n["type"] not in NON_CONNECTABLE
           and n.get("side") not in ("left", "right")]
    has_title = any(n["type"] == "title" for n in nodes)
    origin_y = TITLE_H + 40 if has_title else 0
    content_w = 0.0
    if top:
        rows = _rows_of(top)
        sizes = {str(it["id"]): measure(it) for it in top}
        row_h, row_w = _rows_extent(rows, sizes, TOP_GAP)
        content_w = max(row_w) if row_w else 0.0
        cursor_y = origin_y
        for index, row in enumerate(rows):
            cursor_x = 0  # left-aligned rows, no centering
            for item in row:
                place(item, cursor_x, cursor_y)
                cursor_x += sizes[str(item["id"])][0] + TOP_GAP
            cursor_y += row_h[index] + TOP_GAP

    for node in nodes:
        if node["type"] == "title":
            w, h = node_size(node)
            boxes[node["id"]] = (0, 0, w, h)
        elif node["type"] == "legend":
            w, h = node_size(node)
            boxes[node["id"]] = ((content_w + TOP_GAP) if content_w else 0, origin_y, w, h)

    # side placements: external integrations at the edges, y aligned to the
    # average center of their edge-connected neighbors (connection logic).
    # Multiple nodes on the SAME side are spread evenly over the content
    # span (single-node sides keep neighbor-aligned placement).
    side_nodes = [n for n in nodes if n.get("side") in ("left", "right")]
    if side_nodes and boxes:
        xs = [b[0] for b in boxes.values()]
        xr = [b[0] + b[2] for b in boxes.values()]
        min_x, max_r = min(xs), max(xr)
        y_top = min(b[1] for b in boxes.values())
        y_bot = max(b[1] + b[3] for b in boxes.values())
        for side in ("left", "right"):
            group = [n for n in side_nodes if n.get("side") == side]
            for index, node in enumerate(group):
                nid = str(node["id"])
                neighbors = [str(e.get("target")) for e in edges if str(e.get("source")) == nid] + \
                            [str(e.get("source")) for e in edges if str(e.get("target")) == nid]
                ys = [boxes[nb][1] + boxes[nb][3] / 2 for nb in neighbors if nb in boxes]
                w, h = node_size(node)
                if len(group) == 1:
                    y = ((sum(ys) / len(ys)) - h / 2) if ys else (y_top + (y_bot - y_top) / 2 - h / 2)
                else:
                    span = max(0.0, y_bot - y_top - h)
                    y = y_top + span * index / (len(group) - 1)
                y = max(y_top, min(y, y_bot - h))
                x = (min_x - SIDE_PAD - w) if side == "left" else (max_r + SIDE_PAD)
                boxes[nid] = (x, y, w, h)
    return boxes


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------

def serialize(mxfile: ET.Element) -> str:
    ET.indent(mxfile, space="  ")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            + ET.tostring(mxfile, encoding="unicode") + "\n")


def build_page(spec: dict, page_index: int) -> ET.Element:
    nodes = check_spec(spec)
    edges = spec.get("edges", [])
    by_id = {n["id"]: n for n in nodes}

    diagram = ET.Element("diagram",
                         {"id": f"page-{page_index}",
                          "name": str(spec.get("pageName") or spec.get("title") or "C4 diagram")})
    model = ET.SubElement(diagram, "mxGraphModel", {
        "dx": "1200", "dy": "800", "grid": "1", "gridSize": "10", "guides": "1",
        "tooltips": "1", "connect": "1", "arrows": "1", "fold": "1", "page": "0",
        "pageScale": "1", "pageWidth": "1600", "pageHeight": "900", "math": "0", "shadow": "0"})
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    boxes = layout(nodes, edges)

    def parent_of(node: dict) -> str:
        return str(node["parent"]) if node.get("parent") else "1"

    def depth(node: dict) -> int:
        d, cursor = 0, node
        while cursor.get("parent"):
            cursor = by_id[str(cursor["parent"])]
            d += 1
        return d

    for node in sorted(nodes, key=lambda n: (depth(n), str(n["id"]))):
        if node["type"] == "legend":
            x, y, w, h = boxes["legend"]
            fragment = ET.fromstring(f"<r>{LEGEND_XML}</r>")
            table = fragment[0]
            table.set("parent", "1")
            geom = table.find("mxGeometry")
            geom.set("x", fmt(x))
            geom.set("y", fmt(y))
            root.extend(list(fragment))
            continue
        x, y, w, h = boxes[node["id"]]
        parent = parent_of(node)
        if parent != "1":  # parent-relative coordinates inside boundaries
            px, py = boxes[parent][:2]
            x, y = x - px, y - py
        label, attrs = node_label(node)
        obj = ET.SubElement(root, "object", {"id": str(node["id"]), "placeholders": "1"})
        for key, value in attrs.items():
            obj.set(key, value)
        if label:
            obj.set("label", label)
        cell = ET.SubElement(obj, "mxCell", {
            "style": node_style(node), "vertex": "1", "parent": parent})
        ET.SubElement(cell, "mxGeometry", {
            "x": fmt(x), "y": fmt(y), "width": fmt(w), "height": fmt(h), "as": "geometry"})

    ordered = sorted(edges, key=lambda e: (str(e.get("source")), str(e.get("target")),
                                           str(e.get("description") or "")))
    for index, edge in enumerate(ordered, start=1):
        label, attrs = edge_label(edge)
        obj = ET.SubElement(root, "object", {"id": f"edge-{index}", "placeholders": "1"})
        for key, value in attrs.items():
            obj.set(key, value)
        if label:
            obj.set("label", label)
        style = (EDGE_STYLE.replace("endArrow=blockThin;", "endArrow=none;")
                 if edge.get("arrow") is False else EDGE_STYLE)
        if edge.get("style_extra"):
            style += edge["style_extra"]
        cell = ET.SubElement(obj, "mxCell", {
            "style": style,
            "edge": "1", "parent": "1",
            "source": str(edge["source"]), "target": str(edge["target"])})
        ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})

    return diagram


def build(spec: dict) -> str:
    """Single-page spec or {"pages": [...]} -> serialized .drawio (1..N pages)."""
    pages = spec.get("pages") if isinstance(spec, dict) else None
    if pages is not None:
        if not isinstance(pages, list) or not pages:
            raise DiagramError("spec.pages must be a non-empty list of page specs")
        page_specs = pages
    else:
        page_specs = [spec]
    mxfile = ET.Element("mxfile", {"host": "app.diagrams.net", "type": "device"})
    for index, page_spec in enumerate(page_specs, start=1):
        mxfile.append(build_page(page_spec, index))
    return serialize(mxfile)


# ---------------------------------------------------------------------------
# suggest: derive candidate edges (approval flow, never auto-added)
# ---------------------------------------------------------------------------

def _parent_chain(node_id: str, parent_of: dict[str, str]) -> list[str]:
    chain, cur = [], str(node_id)
    while cur in parent_of and parent_of[cur] != "1":
        chain.append(parent_of[cur])
        cur = parent_of[cur]
    return chain


def _in_scope(src: str, tgt: str, parent_of: dict[str, str]) -> bool:
    """tgt reachable from src's parent: same parent OR one level up."""
    ps, pt = parent_of.get(src), parent_of.get(tgt)
    if ps is None or pt is None:
        return False
    if ps == pt:
        return True
    return pt in _parent_chain(ps, parent_of)


_STORAGE_HINTS = ("minio", "min.io", "s3", "storage", "file")


def _is_storage(node: dict) -> bool:
    tech = str(node.get("tech") or "").lower()
    name = str(node.get("name") or "").lower()
    return any(h in tech or h in name for h in _STORAGE_HINTS)


def suggest_edges(nodes: list[dict]) -> list[dict]:
    """Deterministic candidate edges for user approval. Never applied by build
    unless present in spec.edges. Rules:
      browser -> sibling containers (same parent), tech HTTPS, "Uses"
      services -> queue (kafka) in scope, tech Kafka, "Publishes events"
      services -> db in scope, tech SQL, "Reads/writes"
      services -> storage (minio/s3/...) in scope, tech S3, "Stores files"
    Storage containers (minio/s3/storage/file hints) never originate edges.
    """
    parent_of = {str(n["id"]): str(n.get("parent") or "1") for n in nodes}
    by_id = {str(n["id"]): n for n in nodes}
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(src: str, tgt: str, desc: str, tech: str) -> None:
        if (src, tgt) in seen:
            return
        seen.add((src, tgt))
        out.append({"source": src, "target": tgt,
                    "description": desc, "tech": tech})

    services = [str(n["id"]) for n in nodes
                if n.get("type") in ("container", "container_microservice")
                and not _is_storage(n)]
    browsers = [str(n["id"]) for n in nodes if n.get("type") == "container_browser"]
    storage = [str(n["id"]) for n in nodes
               if n.get("type") == "container" and _is_storage(n)]
    queues = [str(n["id"]) for n in nodes if n.get("type") == "container_queue"]
    dbs = [str(n["id"]) for n in nodes if n.get("type") == "container_db"]

    for b in browsers:
        for c in services:
            if parent_of[b] == parent_of[c]:
                add(b, c, "Uses", "HTTPS")
    for c in services:
        for q in queues:
            if _in_scope(c, q, parent_of):
                add(c, q, "Publishes events", "Kafka")
    for c in services:
        for db in dbs:
            if _in_scope(c, db, parent_of):
                add(c, db, "Reads/writes", "SQL")
    for c in services:
        for s in storage:
            if _in_scope(c, s, parent_of):
                add(c, s, "Stores files", "S3")
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_build(args) -> int:
    spec = load_json(Path(args.spec))
    xml = build(spec)
    Path(args.output).write_text(xml, encoding="utf-8")
    print(f"built {args.output} ({len(xml)} bytes)")
    return 0


def cmd_suggest(args) -> int:
    spec = load_json(Path(args.spec))
    pages = spec.get("pages") if isinstance(spec, dict) else None
    if pages is not None:
        result = [{"page": (p.get("title") or f"page {i}"),
                   "edges": suggest_edges(p.get("nodes", []))}
                  for i, p in enumerate(pages, start=1)]
    else:
        result = suggest_edges(spec.get("nodes", []))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="build_c4", description="content spec (JSON) -> .drawio XML on official C4 templates")
    sub = parser.add_subparsers(dest="command", required=True)
    p_build = sub.add_parser("build", help="build .drawio from a spec")
    p_build.add_argument("--spec", required=True, help="graph-spec JSON (content only)")
    p_build.add_argument("--output", required=True, help="output .drawio file")
    p_suggest = sub.add_parser("suggest", help="propose candidate edges for approval")
    p_suggest.add_argument("--spec", required=True, help="graph-spec JSON (content only)")
    args = parser.parse_args()
    try:
        return (cmd_build if args.command == "build" else cmd_suggest)(args)
    except DiagramError as exc:
        print(f"spec error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # pragma: no cover - unexpected
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
