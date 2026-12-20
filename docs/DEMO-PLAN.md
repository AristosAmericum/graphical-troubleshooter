# Demo Plan — First Graphical Troubleshooter Demo

Concrete plan for demo #1. Source decisions trace to `docs/distilled/` (tesla-corpus-notes, mvp-architecture, requirements-and-tech-stack, graph-ui-circuit-diagrams, kb-content-structure).

## 1. Data sample: LH door cluster

Per the recommendation in `tesla-corpus-notes.md`: **sections 1145 Exterior Door Handles + 1150 Door Glass and Regulators** — 21 core page JSONs plus 7 supporting reference pages (DTCs, Service Mode, Toolbox, Diagnostic Connector, Flat Rate Times, Personal Protection, Ergonomic Precautions), ~1 MB total. Exact GUID filenames are tabulated in that doc.

Why this subset: real troubleshooting narratives (window won't move → Recalibrate; handle frozen → WD-40 maintenance; handle unresponsive → sensor R&R; wind noise → glass Adjust), a dense mostly-closed See-X cross-reference graph (R&R wrapper → R&I worker → Recalibrate follow-up), rich node metadata (FRT, correction codes, Mobile-Capable, torque tables, WARNING/CAUTION), and small enough to hand-verify.

Four references dangle outside the crawl (Door Trim, LV Power Disconnect, Door Pressure Sensor, Front Door Speaker) — modeled as **external leaf nodes**, styled distinctly. LH only; the manual states RH is mirrored.

The subset JSONs get copied into `data/sample/` and committed (the 98 MB corpus stays in claudeExplore).

## 2. Data model

Two provenance layers, kept in separate source files:

- **Tesla-derived** (extracted mechanically from the manual): Component, Procedure, Reference nodes and their edges.
- **Elastic-authored overlay** (hand-written, since the manual has no symptom→cause trees): Symptom, Fault, Check nodes and diagnostic edges. Lives in `data/overlay.json`, merged at build time.

### Node types

| Type | Source | ID scheme | Key properties |
|---|---|---|---|
| `component` | derived from procedure titles + hand-curated hierarchy | slug (`window-regulator-motor-front-lh`) | name, subsystem (1145/1150), parent |
| `procedure` | one per corpus page | Tesla GUID | title, kind (R&R / R&I / Adjust / Recalibrate / Maintenance), frt_hours, correction_code, mobile_capable, torque_specs[], warnings[], source_url |
| `reference` | the 7 supporting pages | Tesla GUID | title, role (DTC list, Service Mode, Toolbox, …) |
| `symptom` | overlay | slug (`window-wont-move`) | description, presentation notes |
| `fault` | overlay | slug (`regulator-motor-failed`) | description, likelihood rank per symptom |
| `check` | overlay | slug (`check-dtcs-service-mode`) | instruction, expected result, discriminates-between faults |
| `external` | dangling See-X targets | slug | title, note "outside crawled corpus" |

### Edge types

| Edge | From → To | Source |
|---|---|---|
| `part_of` | component → component | curated |
| `connected_to` | component ↔ component | curated (door harness/mechanical adjacency) |
| `applies_to` | procedure → component | derived (title parsing) |
| `see` | procedure → procedure \| external | derived (See-X cross-refs, GUID-resolved) |
| `delegates_to` / `followed_by` | procedure → procedure | derived (wrapper R&R → worker R&I → Recalibrate chains, typed subset of `see`) |
| `indicates` | symptom → fault | overlay, ordered by likelihood |
| `located_in` | fault → component | overlay |
| `confirmed_by` | fault → check | overlay |
| `uses` | check → reference | overlay (e.g. DTC check uses Service Mode page) |
| `resolved_by` | fault → procedure | overlay |

ID contract (load-bearing, per mvp-architecture): procedure/reference node IDs **are** the Tesla GUIDs, so graph nodes, source JSONs, and service.tesla.com URLs stay mutually resolvable with zero mapping tables.

## 3. Ingestion: corpus JSON → graph JSON

One build script, `tools/build_graph.cjs` (Node, no deps beyond the stdlib — cheerio allowed if rawHtml parsing needs it):

1. Read `data/sample/*.json` (+ `_manifest.json` title index copied alongside).
2. Per page: take `title`, parse FRT/correction-code/Mobile-Capable from `textContent`, torque tables from `tables`, WARNING/CAUTION/NOTE callouts from `textContent`; article body from `rawHtml` if step text is needed (content precedes the nav; the 200 k cap only clips nav — see tesla-corpus-notes ingestion tips).
3. Build `see` edges by scanning `textContent` for `See <title>` and resolving titles → GUIDs via the manifest; unresolved targets become `external` nodes.
4. Emit `procedure`/`reference` nodes + derived edges.
5. Merge `data/overlay.json` (components, symptoms, faults, checks, and all overlay edges — schema-validated: every edge endpoint must exist).
6. Write `data/graph.json`: `{nodes: [{id, type, label, ...props}], edges: [{source, target, type, ...props}]}` — the single artifact the UI loads.

Deterministic and re-runnable; `data/graph.json` is committed so the demo serves without a build step.

## 4. UI: Sigma.js + graphology

**Pick: Sigma.js** (rendering) with **graphology** (in-browser graph model + traversal), as a static page.

Justification, grounded in the research: the requirements/tech-stack exploration already selected Sigma.js as the visualization layer of the target stack, sized for the production NFR of 1,000–10,000 nodes with <2 s traversals — the demo (~80–120 nodes) runs on the same library it would scale on, no rewrite. The graph-ui research's core UI requirement — interactive diagram where relevant sections are highlighted in response to queries, with node positions retained for highlighting — is exactly Sigma's event + reducer model (click/hover events; per-render node/edge reducers for highlight/dim states). Graphology (Sigma's required data backend) supplies BFS/shortest-path client-side, covering the traversal requirement without standing up JanusGraph/Neo4j for a demo. Alternatives: Cytoscape.js is comparably capable at this scale but departs from the researched stack for no gain; D3 force layouts are hand-rolled interaction work; server-side Graphviz kills interactivity.

Layout: precomputed at build time (graphology-layout-forceatlas2 in the build script) and baked into `graph.json` as x/y so the served page is layout-stable and instant.

Demo interactions (mapping to UR-1/UR-4 in requirements-and-tech-stack):
- Click a **symptom** → highlight its `indicates` faults (likelihood-ordered), their components, checks, and `resolved_by` procedures; dim the rest.
- Click a **component** → highlight neighbors (`connected_to`, procedures that `apply_to` it) — the "click the failed node" pitch moment.
- Click a **procedure** → side panel: FRT, correction code, Mobile-Capable badge, torque table, warnings, link to the live service.tesla.com page; See-X chain highlighted.
- Search box → center graph on match. Node color by type; external nodes hollow/dashed.

Bundle Sigma + graphology locally (`vendor/`) — no CDN dependency, works offline.

## 5. Serving on homeserver

Phase 1 is **fully static**: `index.html` + JS bundle + `data/graph.json`. Serve from a clone on the mini via any static file server on **port 8080** (**3000 and 8000 are already taken on homeserver** — verify 8080 is free before binding, else fall back to 8081):

```
cd ~/graphical-troubleshooter && python3 -m http.server 8080
```

(or `npx serve -l 8080`; wrap in a `launchd` plist once the demo stabilizes). Deploy = `git push origin` from the MacBook, `git pull` in the mini's working clone.

A small Node/Express server is deferred until a feature actually needs one (e.g. overlay editing, per-vehicle history mock in phase 4). Don't build it speculatively.

## 6. Milestones

**Phase 1 — walking skeleton (deliberately small).** Front-door window path only: ~8 pages (1150 index, front closeout panel, front regulator mechanism + motor R&R/R&I, Recalibrate, front glass R&R, glass run seal), one hand-authored symptom (`window-wont-move`) with 2–3 faults/checks. Build script end-to-end → `graph.json` → Sigma page with click-highlight + side panel → served on homeserver:8080. Done when: clicking the symptom visibly walks fault → check → procedure, and the R&R → R&I → Recalibrate chain renders as a path.

**Phase 2 — full door cluster.** All 21 core + 7 reference pages, all four symptom narratives (window won't move, frozen handle, dead handle sensor, wind noise/misaligned glass), external leaf nodes for the 4 dangling refs, search-and-center, type legend, subsystem coloring (1145 vs 1150).

**Phase 3 — procedure depth.** Parse step lists + callouts from `rawHtml` article bodies; render full procedure content (steps, inline torque, WARNING/CAUTION severity styling) in the side panel; FRT/Mobile-Capable badges on nodes; A→B path highlighting between any two nodes.

**Phase 4 — pitch polish (stretch).** Optional re-crawl to close dangling refs (door trim / LV power sections); mock per-vehicle service-history panel (the audit-trail differentiator from requirements-and-tech-stack); a 5-minute scripted walkthrough tying the demo to the Elastic Engineering pitch (`pitch-why-graphs-theory.md`, market-research docs).

Non-goals for this demo: auth, multi-user, CMS/CRM integration, simulation/FMU, AI/ML fault suggestion, image download. All are researched (see distilled docs) and out of scope.
