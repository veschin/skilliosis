---
name: autodrawio-v2
description: "Use when turning a prose/system description, notes, or a batch of services into a C4 .drawio diagram that MUST use draw.io's NATIVE C4 asset pack (official palette templates), when the diagram needs layered groups (subsystems/kafka/storage rows), multi-page output (context + containers), delivery to the draw.io editor (Desktop app or the same #create URL mechanism as the official draw.io MCP), or when an EXISTING .drawio must be parsed back into content JSON (audit/actualization of hand-drawn diagrams; trust-marked derivations). The agent writes content JSON only; scripts build, parse, and deliver."
---

# AutoDrawIO v2 - C4 on the native asset pack, script-driven

The builder uses the [native draw.io C4 palette source (Sidebar-C4.js, v30.0.4)](https://github.com/jgraph/drawio/blob/v30.0.4/src/main/webapp/js/diagramly/sidebar/Sidebar-C4.js), adapted for larger lettering and generation from JSON. Styles, shapes, and placeholder properties (`c4Name`, `c4Type`, `c4Technology`, `c4Description`) remain editable in draw.io. See [LICENSE.drawio](LICENSE.drawio) for the upstream license.

Set `SKILL_ROOT` to the absolute directory containing this `SKILL.md` in your installation. Use Python 3.9 or later to run the scripts listed below. Examples: [context](examples/context.json), [container](examples/container.json), [component](examples/component.json), [layered](examples/demo-layered.json), and [edge routing](examples/demo-edges.json).

## HARD GATE

- Write graph-spec JSON and approved edges. Never hand-write or patch mxGraph XML,
  coordinates, or styles. Use native templates and documented spec fields only;
  use `width`/`height` to override shape size, not position.
- Every delivered diagram must pass the builder's spec validation (exit 0).
- ids grounded in the user's info; `parent` ONLY onto boundaries; `row` = layer order (see Layering).
- Edges are NEVER invented: `suggest` -> user approval -> spec.edges.
- Confluence deployment writes to a remote system. Preview the change, then
  obtain explicit confirmation for the exact destination and updates before mutation.
  If a Confluence skill is installed, follow its write-safety procedure as well.

## Workflow

0. **Ingest an EXISTING diagram** (actualization, audit, re-skin):
   `python3 "$SKILL_ROOT/scripts/parse_c4.py" --input f.drawio --output f.json`
   (or `--input DIR` -> one JSON per .drawio into `--output DIR`). Handles
   hand-drawn Confluence files: `<object>`/`<UserObject>` placeholders,
   compressed pages, multiple sheets (`{"pages": [...]}`), legend/title
   auto-parts skipped. Output is spec-shaped (see "Parse output & trust").
1. **Map info -> spec** (strict C4 vocabulary - table below). One spec file
   = one page; `{"pages": [...]}` = one .drawio with N pages (context +
   containers from ONE input - service pack + subsystem mapping).
2. **Build + validate**:
   `python3 "$SKILL_ROOT/scripts/build_c4.py" build --spec spec.json --output out.drawio`
   (exit 0 on success; the CLI reports errors on stderr).
3. **Edge approval** (optional): `python3 "$SKILL_ROOT/scripts/build_c4.py" suggest --spec spec.json`
   prints candidate edges (web->api, api->kafka, api->db, api->storage);
   present to the user, apply the approved subset to spec.edges, rebuild.
4. **Deliver**: `python3 "$SKILL_ROOT/scripts/open_c4.py" out.drawio` prints one
   `#create` URL per page and opens the file in draw.io Desktop when available,
   otherwise it opens the first page in a browser. Use `--urls` to print URLs
   without opening anything; `--page N`, `--lightbox`, `--dark` refine delivery.
   A `#create` URL contains the complete diagram page; treat it like the source file.
5. **Layout**: use the deterministic grid for containers. Review and arrange
   context pages in draw.io using the placement rules below.
6. **Deploy to Confluence** (when using the `drawio-sketch` macro):
   a. The macro renders the ATTACHMENT as-is - build a SINGLE-page .drawio
      (extract the one page from `{"pages":[...]}` and rebuild) or the page
      shows the wrong sheet.
   b. Render PNG preview under $HOME (flatpak cannot see /tmp):
      `flatpak run com.jgraph.drawio.desktop -x -f png -o "$HOME/diagram.png" f.drawio`
   c. Upload the .drawio attachment NAMED exactly the macro's `diagramName`
      (no extension! filename = attachment title = macro match key).
      POST `/rest/api/content/{pageId}/child/attachment/{attId}/data`,
      multipart `file`, header `X-Atlassian-Token: nocheck`.
   d. Upload `<diagramName>.png` preview the same way.
   e. Bump macro `revision` in page body; PUT page with
      `version.number = current + 1`; keep `diagramWidth` untouched.

## Parse output & trust (parse_c4.py)

Per sheet: `{meta, summary, nodes[], edges[]}`. `type` uses the build-spec
vocabulary; geometry is absolute (group offsets resolved); edge labels split
into `description` + `tech` ("[HTTP]" bracket part). `summary` = counts,
`byType`, `boundaries`, `isolated`, and the trust tallies below.

TRUST RULE: the parser marks derived information separately from source facts:
- edge `"trust": "bound"` - both ends attached in the source XML (fact);
- edge `"trust": "inferred"` + `inferredEnds[]` - legacy floating arrow
  (bare `sourcePoint`/`targetPoint`); attached to the shape under the point
  (drills through unnamed icon groups to their smallest named shape);
  `how` records the reasoning; `name: null` = endpoint in blank space (stays `?`);
- node `"trust": "inferred-name"` + `nameSource: "nearest-text"` - icon shape
  named from the nearest text label (non-C4 pictures).
When actualizing a diagram from parsed JSON, treat inferred content as a
QUESTION to the user, not as source truth.

## Placement (context pages - thought, not algorithm)

Use semantic placement when arranging context pages in draw.io:

- **Vertical axis = data flow direction**: persons / incoming systems on TOP,
  the central system in the MIDDLE, outgoing systems at the BOTTOM. The whole
  diagram reads top-to-bottom like a data flow.
- **Semantic proximity**: place an identity provider beneath the people who use it,
  not beneath unrelated users.
- **Transit clusters**: place an integration gateway one row above the external
  services it mediates, such as a billing service and a notification service.
- **Edge waypoints ONLY to resolve collisions**: a waypoint bends an edge
  around an unrelated shape or through a free corridor (e.g. horizontal lane
  above the central system for top edges). Never decorative.
- **Row spacing ~20/40px**, edges arrowless (`"arrow": false`) unless the user
  says otherwise - an unlabeled directionless edge reads as a two-way link.

The builder does not accept per-node `x`/`y` or edge `points` in the spec.
Use `row` and `side` for the initial layout, then arrange the generated file in
draw.io. Rebuilding regenerates the grid; preserve any hand-arranged version.

## Node types (the full official C4 shape zoo)

| spec type | official template | tech | notes |
|---|---|---|---|
| `person` / `external_person` | Person (blue / grey) | no | person2 stencil, fixed aspect |
| `system` / `external_system` | Software System (blue / grey) | no | context level |
| `container` | Container | yes | plain app/service |
| `container_db` | Data Container (cylinder) | yes | PostgreSQL, ClickHouse, MinIO, or other data stores |
| `container_queue` | Message Bus Container (sideways cylinder) | yes | Kafka |
| `container_microservice` | Microservice Container (hexagon) | yes | |
| `container_browser` | Web Browser Container (browser chrome) | yes | web front end (for example, React) |
| `component` | Component | yes | component level |
| `system_boundary` / `container_boundary` | Scope Boundary (dashed) | no | the only valid `parent`s |
| `title`, `legend` | Diagram title / Legend table | no | auto-added from spec `title`/`legend` |

Edge fields: `source`, `target`, `description`, `tech`, and `arrow`.

## Conventions

- **Never invent `description` or edge labels.** Use only supplied wording or
  the supplied expansion of an abbreviation. If wording is missing, leave the
  field empty and ask.
- **Separate technologies with commas**: `"Java, Spring Boot"`, `"JavaScript, React"`.
- **Every container carries a real tech stack** (checked against the actual
  repo: build.gradle/pom.xml -> "Java, Spring Boot"; pyproject/requirements ->
  "Python"; package.json+webpack -> "JavaScript, React"; products keep their
  own name: "Keycloak", "Apache Airflow", "Pentaho Data Integration").
  Exception: omit the stack when explicitly requested.
- **File storage uses a cylinder**: use `container_db` for MinIO, S3, or another file store.
- **Highlight delivered/modified work**: spec `fill` on a container paints it
  (for example, green `#A5D6A7` with black text).
  Boundary `fill` paints a group (e.g. storage layer `#E8F5E9`).
- **Page name vs canvas title**: `pageName` sets ONLY the sheet tab name (no
  canvas object); `title` draws a canvas header. Use `pageName` alone for a tab-only label.
- **Prefer arrowless context edges**: set `"arrow": false` for a two-way link.
  Directional arrows only when the user asks; omitted `arrow` produces an arrow.
- **Visual style**: boundaries have a white fill
  `#FFFFFF` + `strokeWidth=2`; text scaled up - names 20px, descriptions 14px,
  shape/tech 15px, edge labels 13px, legend 20/15; edges `strokeWidth=2`.
- **Placement (semantic)**: users/persons on TOP, DBs/storage on BOTTOM rows,
  external integrations at the EDGES via `side: left|right` (top-level
  only) - placed outside the content, vertically aligned to their connected
  neighbors (connection logic); no edges -> content middle. Multiple side
  nodes on one side are spread evenly over the content span.
- **Order container groups by size** with explicit `row` values when the largest
  should appear first. Within a row, browser containers sort first, then other
  nodes by ID.
- **Edge labels SHORT**: description 1-2 words (slash ok: "Auth", "CRUD",
  "Syncs"), tech = comma list in brackets ("[OIDC, HTTP, JWT]").
- A `legend` adds the colored-swatch legend adapted from Sidebar-C4.js v30.0.4.
- **Edges connect shapes DIRECTLY** (no port pins, no waypoints by default):
  drawio picks the perimeter port itself and RE-PICKS it when a shape is
  dragged. Use the separate link-routing workflow to adjust an existing diagram.

## Layering (groups + grid)

- Siblings WITHOUT `row`: row-major sqrt grid, even spacing, LEFT-aligned rows
  (no centering - odd tails don't float in the middle).
- With ANY `row` (int) on a sibling: one grid row per distinct value, ascending
  order = top-to-bottom LAYER ORDER; items without `row` go last.
- Rows are left-aligned. Use `row` within a group to put its browser front ends
  above the other containers.
- Horizontal gap inside boundaries `GAP_X=24`, vertical `GAP_Y=50`; boundary
  height gets `BOUNDARY_EXTRA_H=20` so labels never clip.
- The [layered example](examples/demo-layered.json) uses an "Example Platform"
  system boundary with subsystem boundaries at `row: 0`, an event bus at `row: 1`,
  and data stores at `row: 2`. People sit above the boundary; external systems use `side`.

## Link routing (route_links.py)

Blocks are arranged by hand; the links of one block are then fanned like tracks on a board. The
block is the hub: the figure its links leave, or the figure they arrive at.

    python3 "$SKILL_ROOT/scripts/route_links.py" --hub NAME file.drawio --dry-run
    python3 "$SKILL_ROOT/scripts/route_links.py" --pair 'SRC>DST' file.drawio --dry-run

Omit `--dry-run` to save the routes back to the file.

Every rule is a constant or a function in the script:

- `STEP = 40` between neighbour links: slots on the hub edge and lanes in the corridor;
  `GROUP_GAP = 40` from a group edge to the nearest lane; `TARGET_GAP = 40` from the last lane to
  the row group edge; `CORNER_PAD = 40` from a slot to the block's corner; `ENTRY_STUB = 110` a
  route may spend inside the target group (the frame's label band).
- A ladder holds the links whose far ends lie on one side of the hub; the incoming and outgoing
  links of one block share one ladder, because they share the corridor.
- Slots on the hub edge, STEP apart, ordered by the far end, kept inside the block.
- Lanes STEP apart from the group edge; two runs never share a lane when they overlap; fewest
  crossings first, then fewest lanes, then the wanted order - incoming nearest the hub, outgoing
  far to near; a lane already used by another ladder is skipped.
- A target standing under its own slot takes a straight drop, no run.
- A solo link (no ladder) runs in a free band - the target's own level first, then the hub's row
  height, then under the row - and enters the side it came by; only the exit and the entry may
  stub inside a group frame.
- A row whose group edge would be cut moves away from the hub by the deficit.
- Links stay floating: only waypoints are written, never `exitX`/`entryX` pins.

`verify()` reports collinear overlaps, bends inside a frame and a lane crossing a foreign block;
what draw.io draws from the perimeter to the first point, and where labels land, is read off the
image, not from the file.

## Repair after Arrange > Layout

After arranging a sheet in draw.io, repair the links and frames without redoing the layout.

What the arrange pass rewrites:

1. **It pins every link to a named side of its figures** - `exitX`/`exitY`/
   `entryX`/`entryY` (with `exitDx`/`exitDy`/`entryDx`/`entryDy`,
   `exitPerimeter`/`entryPerimeter`) in the edge style. The sheets keep links
   FLOATING: with no side attribute draw.io picks the nearest perimeter port
   itself and re-picks it when a shape moves.
2. **It shrinks a group frame onto its children**, so the frame loses the inner
   padding the builder sets: `PAD` (=30) on the sides the label does not sit on,
   `PAD + BOTTOM_PAD + BOUNDARY_EXTRA_H` (=110) on the side it sits on - below the
   lowest child by default, above the top child when the label was moved to the
   frame top (`verticalAlign=top`).

The repair script updates the file in place (frames grow outward and
their children keep their absolute positions, so the arrangement stays where it
stands):

    python3 "$SKILL_ROOT/scripts/fix_layout.py" sheet.drawio
    python3 "$SKILL_ROOT/scripts/fix_layout.py" --check sheet.drawio

Then verify, in this order:

- blocks and edges on the page still equal the spec (a build/parse count);
- `--check` reports the sheet clean: no edge keeps a side attribute, every frame
  is back on its padding;
- every block sits inside its frame and no two blocks overlap;
- only the frames moved - children keep their absolute coordinates;
- **links crossing foreign blocks are NOT checkable from the file**: draw.io
  computes the route at render time (and the arrange pass drops saved edge
  waypoints), so judge that on the image or by eye, never from XML geometry.

## MCP alignment (why the scripts exist)

The official draw.io MCP (jgraph/drawio-mcp) does NOT drive a live editor - it
opens diagrams; open_c4.py implements the same mechanism (`#create=` +
`{"type":"xml","compressed":true,"data":base64(deflateRaw(encodeURIComponent(xml)))}`,
verified byte-for-byte against drawio's Graph.decompress - no MCP client needed.
When a host HAS the drawio MCP configured:
| MCP tool | v2 equivalent / note |
|---|---|
| `open_drawio_xml` (lightbox, dark, `routing:"libavoid"`) | open_c4.py; libavoid only via MCP param |
| `search_shapes` | not needed for C4 (native templates built in); use for supplementary icons |
| `open_drawio_csv` / `open_drawio_mermaid` | NOT C4 (generic shapes) - out of scope |
| `list_pages` / `get_page` / `set_page` | covered by build's multi-page `{"pages": [...]}` + desktop delivery |

## Current state

The skill ships five Python 3 scripts and five JSON examples. Build and parse
support single- and multi-page diagrams; use a single page for link routing.
The desktop path uses Flatpak; the URL-only path requires no editor installation.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `drawio -x` export "input file not found" | flatpak sandbox: /tmp is private | put files/outputs under $HOME |
| label shows `%c4X%` literally | attribute missing for a placeholder | rebuild via tool, never hand-patch |
| person not resizable / edge to title rejected | official template constraints (`resizable=0`, `connectable=0`) | by design; connect real elements |
| browser URL fails to load diagram | transport layer mangles long fragment | open in a real browser or use the Desktop path |
| GUI opens file without C4 styling | file edited by hand / old generator | rebuild from spec with the tool |
| legend renders blank (no colors) | old template with `fillColor=none` rows | official swatch template `_legend_xml` (v2) |
| edges tangle/cross shapes | many-to-many edge fan (classic router) | curated set (one data target per subsystem); heavy: MCP libavoid |
| diagram looks cluttered | grid layout is intentional | arrange manually in drawio |
| links of one block overlap or bend in group frames | the block's links were not fanned | use the link-routing script, then inspect the rendering |
| links glue to shape sides or frames lose their padding after Arrange > Layout | draw.io set pins and shrank frames | use the repair script as described above |
| a link runs through an unrelated block after an arrange pass | the arrange pass drops saved edge waypoints; draw.io routes at render | judge on the image; whole-file geometry cannot decide it |
| Confluence page shows wrong sheet after deploy | multi-page .drawio uploaded, macro renders whole attachment | build SINGLE-page file (extract one page from spec) before upload |
| Confluence macro empty after deploy | attachment title != diagramName (filename became title) | upload file named exactly `diagramName`, no extension |
| Confluence PUT 409 "Version must be incremented" | version.number = current | send current + 1 |
| parse: edges show `?` endpoints | legacy floating arrow (no source/target attr in XML) | check `inferredEnds[].how`; `name: null` = truly unattached - ask the user where it pointed |
| parse: node names look guessed | icon picture (non-C4), names from nearest text | `trust: "inferred-name"` marks them; verify against the PNG render |

## Session mistakes

- Missing container technology must not leave a literal `%c4Technology%` label.
- The build spec does not encode hand layout. Keep the edited `.drawio` file
  rather than regenerating it when only routing or frame repair is needed.
- Confluence matches the attachment title to `diagramName`. Do not add an
  extension to that title, and do not change `diagramWidth`.

## Scripts

| Script | Purpose |
|---|---|
| [`$SKILL_ROOT/scripts/build_c4.py`](scripts/build_c4.py) | Build from single- or multi-page JSON; suggest edges for approval |
| [`$SKILL_ROOT/scripts/open_c4.py`](scripts/open_c4.py) | Open in Desktop or emit a `#create` URL per page |
| [`$SKILL_ROOT/scripts/parse_c4.py`](scripts/parse_c4.py) | Parse `.drawio` into content JSON with trust markers |
| [`$SKILL_ROOT/scripts/route_links.py`](scripts/route_links.py) | Fan links out or in; route a single link by a free band |
| [`$SKILL_ROOT/scripts/fix_layout.py`](scripts/fix_layout.py) | Unpin links and re-pad container frames; `--check` reports only |

Before delivery, build successfully, verify edge approval, and inspect the
rendered diagram for routing problems if it was arranged by hand.
