---
name: d2
description: "Author, review, and optionally render formal software architecture diagrams in D2 v0.12 (context, container, sequence, SQL/ERD, data-flow) using local d2-server (localhost:3333) with C4 monochrome auto-trace, TALA best-seed, and deterministic /audit gate. Use only when explicitly asked to design, write, review, or render a diagram."
---

# D2 Architectural Diagrams (v0.12 + d2-server)

Formal, strictly unified D2 diagrams for software architects. Default layout engine: `tala`. Styling, C4 monochrome mode, edge-trace coloring, boundary arrow weight, and consistency auditing live in [`d2-server`](https://github.com/veschin/d2-server) (`http://localhost:3333`) — write ZERO CSS, ZERO hex codes, and ZERO manual dimensions in `.d2` source.

Set `SKILL_ROOT` to the directory containing this `SKILL.md`.

## Prerequisites (`d2-server`)

Requires a running local [`veschin/d2-server`](https://github.com/veschin/d2-server) (D2 v0.12 + TALA + `POST /audit` + `style=c4` + `--auto-trace` + `--best-seed`):

```bash
git clone https://github.com/veschin/d2-server && cd d2-server && make compose-up
"$SKILL_ROOT/scripts/d2ctl.sh" health   # override URL with D2_SERVER=...
```

---

## 1. Design Gate (Before Writing D2)

1. **Audience & question**: who reads the diagram and what single architectural question it answers.
2. **Abstraction level**: on Context/Container diagrams, **1 box = deployable process, runtime, store, or external system** — NEVER draw internal source files or language interfaces as separate boxes.
3. **Budget**: 5–12 leaf nodes (hard cap 15), <= 20 edges, nesting depth <= 2, zero single-child wrapper containers.
4. **Source grounding**: every node and edge verified in code, contracts, or specs.
5. **Layout**:
   - `tala` + `--best-seed` — default for Context, Container, and Data-Flow diagrams (`vars.d2-config: { layout-engine: tala; pad: 16 }`).
   - `layout: grid` — ONLY inside leaf peer catalogs with no cross-cell edges.
   - `layout: sequence` — interaction timelines (D2 v0.12).
   - `direction: right` + `tbl_*` — SQL ERDs.

User instructions override any default in this skill.

---

## 2. Unified Visual Library (`d2-server`)

Every node and container MUST use a prefix from `d2-server`'s `resources/default-styles.d2` (fixed compact sizes, bold `2.5px` internal arrows, automatic `4–4.5px` heavy arrows for `*_user`, `ex_*`, `cloud_*`):

| Prefix / Suffix | Shape | Role |
|---|---|---|
| `*_user` | `c4-person` | Actors, operators (heavy + `4.5px` blue arrows) |
| `ex_*` / `cloud_*` | `rectangle` / `cloud` | External systems & SaaS APIs (heavy + `4px` dark arrows) |
| `ops_*` | `rectangle` (dark) | **All DevOps / infra**: K8s, Docker, CI/CD, sandboxes, workspaces |
| `j_*`, `py_*`, `bld_*`, `rs_*`, `go_*`, `ts_*`, `cpp_*` | `rectangle` | Services by stack (Java, Python, Blood, Rust, Go, TS/Node, C++) |
| `mf_*` / `qu_*` | `document` / `queue` | Frontends / Message queues & brokers |
| `db_*` / `s3_*` | `cylinder` / `stored_data` | Databases / Object & file storage |
| `dag_*` | `step` | Real DAG / Airflow / pipeline / recipe stages only |
| `pkg_*` / `cfg_*` | `package` / `page` | SDKs & libraries / Manifests & configs |
| `tbl_*` | `sql_table` | Relational tables / ERD entities |
| `gf_*` / `g_*` | container (`bottom-left`) | Focal system (sage dashed) / Domain group (lavender; nested `*.g_*` white dashed) |

- **No hexagons.** Gateways, proxies, and connectors are normal service boxes (`bld_*`, `j_*`, `go_*`).
- **Two clean color modes (via server flags — ZERO manual colors in `.d2`)**:
  - **Dense Context / Container (PRIMARY)**: `--style c4 --auto-trace --best-seed` — server turns internal surfaces into calm C4 monochrome (`#2395d3`) and automatically paints matching border + outgoing arrow colors on high-fanout nodes so unavoidable crossings remain effortless to trace.
  - **Simple Multi-Stack / Data-Flow / Sequence**: default stack fills + uniform dark bold arrows (no `--style c4`, no `--auto-trace`).

---

## 3. Hard Prohibitions (Enforced by `POST /audit`)

- **Node label = `label\n[stack]` ONLY** (max 3 lines, <= 20 chars per line via explicit `\n`).
- **Container label = short domain name ONLY**.
- **Edge label = `[Protocol]` or terse 1–3 word op ONLY** (up to 6 words in sequences).
- **Zero metatext**: no `FR-`/`NFR-` IDs, no emojis, no legends, no comments in output `.d2`.
- **Zero alphabetical sorting**: declare nodes and edges in execution/data-flow order and target proximity.
- **No `shape: port`** unless a module has >= 3 distinct external protocol interfaces and needs explicit port pinning.

---

## 4. Sequence & ERD Rules

- **Sequence (`layout: sequence`)**: exact required actors left-to-right using prefix IDs; group multi-phase flows with `shape: edge-group` when phases > 1 (never wrap a single phase); isolate every loop as a nested subgroup (`"loop [condition]"` ); dashed replies (`style.stroke-dash: 3`); exclusive branches (`shape: edge-group {branched: true; numbered: true}`).
- **SQL ERD (`tbl_*`)**: `direction: right`; columns declared implicitly from FK edges; target table `style.fill` = incoming FK `style.stroke`; normal FKs unlabeled; self-loops use `style.stroke-width: 4` + `\n`-wrapped key mapping.
- **D2 v0.12 reserved keys**: quote `"layout"`, `"grid-map"`, `"steps"`, or keys with `.`, `:`, `{`, `#`, `<`, `;`.

---

## 5. Mandatory Closed Verification Loop & Artifact Hygiene

1. **Default output is clean `.d2` code only.** Export `.svg`/`.png` into a repo ONLY when explicitly requested or embedding in a document (e.g. `README.md`).
2. **Run deterministic `d2ctl.sh audit` BEFORE showing any diagram** (exit 0 required; fix all Hard FAIL defects first):
   ```bash
   "$SKILL_ROOT/scripts/d2ctl.sh" format diagram.d2
   "$SKILL_ROOT/scripts/d2ctl.sh" audit diagram.d2 --style c4 --auto-trace --best-seed
   "$SKILL_ROOT/scripts/d2ctl.sh" preview diagram.d2 /tmp/preview.png --style c4 --auto-trace --best-seed
   ```
3. Visually inspect `/tmp/preview.png` (using your file/image viewer tool) looking **strictly for defects** (whitespace bloat, awkward loops, misaligned hierarchy, extraneous boxes). Never leave temporary PNG/SVG/.bak files in the repo.
4. Export final artifact only when needed:
   ```bash
   "$SKILL_ROOT/scripts/d2ctl.sh" render diagram.d2 out.svg --style c4 --auto-trace --best-seed
   ```
