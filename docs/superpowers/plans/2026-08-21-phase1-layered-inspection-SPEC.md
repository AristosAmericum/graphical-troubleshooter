# Phase 1 Spec — Layered Door Inspection ("Window Regulator Access Path")

Date: 2026-08-21. Status: approved approach (judge verdict: Memo 3 — 3D-context + Elastic-drawn layered door cutaway, with grafts from Memos 1 and 2).

## 1. User requirement (verbatim)

> Phase 1's result must be "a render or a Tesla model that can be inspected through its real physical layers" — an interactive visual where the user peels/steps through the actual physical construction layers of (part of) a Tesla, in the browser. Layers must be REAL (grounded in the Tesla Model Y 2025 service manual corpus, e.g. door trim -> closeout panel -> regulator/motor -> glass -> exterior handle/skin), not invented. Each layer must link to real corpus data (procedures/components with FRT, torque, warnings) because this is the Elastic Engineering graphical troubleshooting KB demo.

## 2. Chosen approach and why

**Hybrid: recognizable-car context + Elastic-authored layered door cutaway.** The core deliverable is an interactive, static-served page where an original Elastic-drawn SVG cutaway of the **LH front door** is peeled layer by layer. Layer identity and order are extracted from the manual's own See-X disassembly chain (R&R → R&I → Recalibrate), and every layer opens a side panel of real corpus data (FRT, correction code, Mobile-Capable, torque, WARNING/CAUTION, deep link to the live manual page). A verified CC-BY community GLB of a Tesla supplies the literal "Tesla model" moment as **flag-gated garnish, wired last**, with an Elastic-drawn SVG car-silhouette locator as the always-working default.

Why this and not the alternatives:

- Tesla's own illustrations are off the table for phase 1: every image URL returns HTTP 403 to non-browser clients, the corpus holds zero image bytes, and service.tesla.com terms prohibit use for marketing — a pitch demo is marketing use (`docs/superpowers/plans/research/corpus-illustrations.md`, `tesla-official-assets.md`). The safe pattern is the one DEMO-PLAN already specifies: zero embedded Tesla pixels, extracted factual metadata with provenance labeling, `source_url` deep links.
- Pure 3D (Memo 1) gates the whole phase on unverified door-mesh separability and a human Sketchfab download; pure 2D (Memo 2) concedes the literal "render or a Tesla model" wording. This approach keeps the feasible SVG core on the critical path and the 3D moment off it.
- It preserves DEMO-PLAN: same phase-1 page subset (plus two 1145 pages for the outermost layer), same `tools/build_graph.cjs`, identical `data/graph.json` contract plus one tiny curated `data/layers.json`. Phase 2's Sigma graph becomes a second renderer over the same artifact, not a fork.

**Honesty scoping (mandatory):** the view is titled and captioned the **"Window Regulator Access Path — LH Front Door"**, not "the" door construction stack. The See-X chain encodes one real disassembly path, not a total ordering of every door part; the caveat is displayed in the UI.

## 3. Asset sources (verified only)

| Asset | Source | License / constraint |
|---|---|---|
| Corpus data (10 page JSONs) | `/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual/` (crawled 2026-04-16; read-only) | Openly published manual; extract **factual metadata only** (FRT, correction codes, torque, callout text, titles, URLs). Never fetch/hotlink `images[]` URLs; never republish page text bodies; deep-link `source_url` instead |
| Door cutaway + car locator SVGs | Elastic-authored original line art (created in this phase) | Elastic Engineering original. Manual pages may be viewed in a human browser as visual *reference only* — never pixel-trace a Tesla figure |
| 3D context model (optional, flag-gated) | "Tesla 2018 Model 3" by Ameer Studio — https://sketchfab.com/3d-models/tesla-2018-model-3-5ef9b845aaf44203b6d04e2c677e444f — ~21.6 MB GLB, 684k tris; multi-mesh separability confirmed for frunk/trunk (jamesalmeida/tesla-infotainment); door-region separability **unverified** → go/no-go gate | CC BY 4.0 (commercial OK). Sam must download manually (free Sketchfab account). Keep Sketchfab's `license.txt` beside the GLB; credit line in page footer and README. Labeled "community model — a Model 3, not a Tesla asset". Never commit the GLB without a deliberate decision (origin has no LFS) |
| three.js (only if GLB gate passes) | npm `three`, copied into `vendor/three/` | MIT; vendored locally, no CDN |

Excluded: all NC-licensed Model Y meshes (BloxBloger 2025/2026, iSteven 2019 — NonCommercial forbids pitch use); FetchCFD rehosts (added restrictions); Tesla EPC/presskit/owner's-manual imagery (`tesla-official-assets.md`, viable=false); local mesh generation (`local-mesh-generation.md`, viable=false).

## 4. The real physical layers (LH front door, grounded)

Peel order = the manual's See-X access path, interior → exterior. Metadata below was extracted from the corpus JSONs on 2026-08-21 and is re-verified by hand in the implementation plan.

| # | Layer | Component id(s) | Grounding corpus page(s) | Correction code / FRT / Mobile |
|---|---|---|---|---|
| 1 | Door trim (interior) — **external node**, dashed | `door-trim-front-lh` | Referenced ("See Door Trim - Front - LH (Remove and Replace)") by `GUID-85E135ED` and `GUID-B1479C25`; page itself outside crawled corpus | — |
| 2 | Window regulator closeout panel | `closeout-panel-front-lh` | Closeout Panel - Window Regulator - Front Door - LH (R&R) `GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A` | 1150010502 / 0.66 h / Not Mobile |
| 3 | Window regulator mechanism | `window-regulator-mechanism-front-lh` | Window Regulator Mechanism - Front Door - LH (R&R) `GUID-800A2FB3-5649-4A79-BF0D-E7EB60207751` | 1150010702 / 0.72 h / Mobile |
| 4 | Window regulator motor | `window-regulator-motor-front-lh` | Motor R&R `GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3`; Motor R&I `GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE`; Window Regulator (Recalibrate) `GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591` | 1150010032 / 0.24 / Mobile; 1150010031 / 0.18 / Not Mobile; 11500010 / 0.05 / Mobile |
| 5 | Door glass | `door-glass-front-lh` | Glass - Door - Front - LH (Model Y Premium) (R&R) `GUID-B1479C25-E921-47DA-B9DA-228C453BE922` | 1020010102 / 0.30 h / Mobile |
| 6 | Glass run seal | `glass-run-seal-front-lh` | Glass Run Seal - Front Door - LH (R&R) `GUID-2DD95E3C-29F3-40C8-8B06-6BDC049197A9` | 1150010102 / 0.24 h / Mobile |
| 7 | Exterior handle + handle sensor (outer skin) | `exterior-door-handle-front-lh`, `door-handle-sensor-front-lh` | Door Handle Outer - Passive - LH - Front (R&I) `GUID-16C00965-038B-4F9E-8C19-4687F4B59D05`; Sensor - Exterior Door Handle - Front - LH (R&R) `GUID-DCE46D30-A834-4EFF-86AB-5109C021670C` | 1145010212 / 0.66 h / Mobile; 1145010032 / 0.60 h / Mobile |

Tenth page: 1150 section index `GUID-D5F92D7C-D501-48DF-9C55-9ACCB87C959B` (a `reference` node). Layer-order edge cases resolved by the curated `data/layers.json` (~30-minute human curation pass): the handle/sensor procedures route inward through the closeout panel while sitting outermost physically; regulator mechanism, motor, and glass overlap in one plane — order follows the access path, and the UI says so.

Known dangling See-X targets modeled as `external` nodes: Door Trim, LV Power, Door Pressure Sensor, Front Door Speaker, Gateway (Unlock), Inner Belt Seal, Outer Belt, Exterior Mirror.

## 5. Data contract

- `data/sample/` — the 10 corpus page JSONs + `_manifest.json`, copied verbatim (committed; ~1 MB).
- `data/overlay.json` — Elastic-authored: component nodes, `part_of`/`applies_to` edges, one symptom (`window-wont-move`) with 2 faults and 1 check per DEMO-PLAN phase 1.
- `data/graph.json` — built by `tools/build_graph.cjs` (Node stdlib only, deterministic, committed): `{nodes: [{id, type, label, ...props}], edges: [{source, target, type, ...props}]}`. Procedure/reference ids **are** Tesla GUIDs (DEMO-PLAN ID contract). Procedure props: `kind`, `frt_hours`, `correction_code`, `mobile_capable`, `torque_specs[]`, `callouts[]`, `source_url`, `provenance`. See-X edges typed: `delegates_to` (R&R→R&I, same component title), `followed_by` (→ Recalibrate), else `see`.
- `data/layers.json` — curated: `{view_title, caveat, layers: [{order, layer_id, label, svg_id, component_ids[], external, procedure_guids[], narration}]}`, validated by `tools/validate_layers.cjs` (every GUID exists in graph.json, every svg_id exists in the SVG, orders contiguous).

## 6. UI behaviors

1. **Peel/step interaction:** a vertical layer rail (7 layers) plus Prev/Next buttons and ArrowLeft/ArrowRight keys step through the stack. Layers already peeled fade to ~18% outline; the active layer renders full-strength in the accent color; deeper layers wait at reduced opacity. Clicking a rail entry or an SVG layer group jumps to that layer.
2. **Peel-step narration (Memo 2 graft):** every step shows a narration line stating where you are and how the manual got there — e.g. "Step 4 of 7 — Window Regulator Motor. R&R (1150010032, FRT 0.24 h) delegates to R&I (1150010031, FRT 0.18 h) and is followed by Recalibrate (11500010, FRT 0.05 h)." The rail is a live rendering of the R&R→R&I→Recalibrate chain — DEMO-PLAN's phase-1 "done" criterion.
3. **Click layer → side panel:** for each grounding procedure: title, kind badge (R&R/R&I/Recalibrate/Maintenance), FRT hours, correction code, Mobile-Capable badge, torque-spec table (when the source page has one), WARNING/CAUTION callouts styled by severity, See-chain breadcrumb (`delegates_to` / `followed_by` targets), and a "View in Tesla Service Manual" link whose href equals the corpus page's `url` (opens live service.tesla.com in a new tab — no Tesla content embedded).
4. **External layer rendering:** door trim renders dashed/hollow with the note "outside crawled corpus" and the list of procedures that reference it.
5. **Symptom scenario:** a "Scenario: window won't move" chip renders the overlay's fault → check → procedure path textually and highlights the layers holding the resolving procedures (Recalibrate, Motor R&R).
6. **Car context:** default landing shows an Elastic-drawn SVG car silhouette locator with the LH front door highlighted; clicking it scrolls to the cutaway. With `?context=3d` **and** a passed GLB gate, a three.js viewer of the CC-BY GLB replaces the locator (door-mesh dimming if the node tree allows, else a screen-space hotspot — decided at the gate, before any three.js wiring).
7. **Provenance surfaced in the UI (three tiers):** badges/legend distinguishing **Tesla-derived** metadata, **Elastic-authored** geometry/curation/overlay, and **community CC-BY** 3D model (with author + license + Sketchfab link in the footer, mirrored in README).

## 7. Serving requirement

Fully static: `index.html` + CSS/JS + `data/*.json` + `assets/*.svg` (+ optional `vendor/three/`, `assets/context/*.glb`). Served on the Mac mini **homeserver** at port **8080** (3000 and 8000 are taken; verify 8080 free, fall back to 8081): `python3 -m http.server 8080` from the working clone. Deploy = `git push` from the MacBook, `git pull` on the mini — push only with Sam's explicit go-ahead. Everything works offline; no CDN, no server code.

## 8. Non-goals (phase 1)

- No Tesla image bytes: no crawling, fetching, hotlinking, or committing any `images[]` URL content. No Playwright/browser automation.
- No Sigma.js graph view (phase 2), no full 21+7-page cluster (phase 2), no rawHtml step-list parsing (phase 3), no per-vehicle history (phase 4).
- No auth, CMS, database, Express server, AI fault suggestion, FMU/simulation.
- No committing the GLB; no committing `node_modules`; no force layout / x-y baking (cutaway doesn't need it).
- No RH door (manual states RH is mirrored).

## 9. Acceptance criteria (testable)

1. `npm test` (`node --test`) passes: parser unit+integration tests, graph-build tests, peel-logic tests, layers validation test.
2. `node tools/build_graph.cjs` regenerates `data/graph.json` byte-identically (deterministic); the graph contains exactly 9 `procedure` nodes, 1 `reference` node, the 7+ overlay component nodes, and `external` nodes including `door-trim-front-lh`; every edge endpoint resolves (validator throws otherwise).
3. Motor chain is typed in the data: edges `GUID-B678C0FE… → GUID-85E135ED…` (`delegates_to`) and `GUID-B678C0FE… → GUID-BE32E0AF…` (`followed_by`) exist.
4. `node tools/validate_layers.cjs` exits 0: 7 layers, contiguous order 1–7, every `procedure_guid` present in graph.json, every `svg_id` present in `assets/door-cutaway.svg`.
5. **User can step through 7 real physical layers** (6 corpus-grounded + door trim as labeled external) with Next/Prev, arrow keys, rail clicks, and SVG clicks; each step updates the narration line naming the layer and its access procedure with FRT.
6. Clicking each grounded layer opens the side panel showing, for every grounding GUID: title, kind, FRT, correction code, Mobile-Capable badge, torque rows where the source page has them (e.g. closeout panel shows the 4.5 Nm / 3.3 lbs-ft × 11-bolt row), callouts where present (e.g. door glass shows 1 WARNING + 2 CAUTIONs), and an `https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/GUID-….html` link equal to the corpus `url`.
7. The page header shows "Window Regulator Access Path — LH Front Door" plus the one-path caveat; it never claims to be the complete door construction stack.
8. Provenance legend with the three tiers is visible; every side-panel data block is badged Tesla-derived; narration/geometry badged Elastic-authored; if 3D context is enabled, the CC BY 4.0 credit (author, model link, license, "modifications" note) appears in the footer and README.
9. With no GLB present, the page is fully functional (SVG locator default). The 3D view loads only via `?context=3d` and only after `docs/superpowers/plans/glb-gate-decision.md` records a decision; `assets/context/license.txt` exists whenever the GLB does.
10. Serving: from the repo root, `python3 -m http.server 8080` + `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/index.html` prints `200`; same check passes on homeserver:8080 after deploy.
11. The served page makes zero requests to service.tesla.com (deep links navigate only on user click); no Tesla raster/vector art exists anywhere in the repo.
12. The hand-verification checklist (every layer's FRT/correction code/Mobile/torque/callouts vs. the source JSONs) is completed and checked off in the plan.
