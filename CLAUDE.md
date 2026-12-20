# CLAUDE.md — graphical-troubleshooter

Durable guidance only. No session logs.

## What this project is

Elastic Engineering, LLC demo of a graphical knowledge-base app for field service troubleshooting: a small interactive graph (symptoms → faults → checks → procedures → components) built from the openly published Tesla Model Y 2025 service manual. The research behind it (`docs/research/`, distilled in `docs/distilled/`) is medical-device oriented; Tesla is the public stand-in domain. The demo goal and all concrete build decisions are in `docs/DEMO-PLAN.md` — read it before implementation work.

## IP separation — hard constraint

This repo is **Elastic Engineering** work, not employer work.

- Use **only public/open data**: Tesla's published service manual, open-source libraries.
- **Never** bring in employer IP, internal documents, tooling, or knowledge of specific systems; never any medical-device customer data.
- Medical-device content here stays at the level of the public market research and generic FSE domain framing already in `docs/`.

## Repo layout

| Path | Contents | Rules |
|---|---|---|
| `docs/distilled/` | Distilled markdown of the research | Working references; keep in sync with research if ever re-distilled |
| `docs/DEMO-PLAN.md` | First-demo plan | Update as decisions change |
| `tools/crawl_tesla_manual.cjs` | Playwright BFS crawler for service.tesla.com | 1.2 s polite delay — keep it; don't hammer Tesla's site |

## Tesla corpus

- **Location (not in this repo):** `/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual/` — 220 page JSONs + `_manifest.json`, 98 MB, crawled 2026-04-16.
- **Never commit the full corpus here** (98 MB is mostly repeated sidebar-nav HTML). Committing the small demo subset (~1 MB of selected page JSONs) into `data/` is fine.
- **Get the demo sample:** copy the GUID files listed in `docs/distilled/tesla-corpus-notes.md` (LH door cluster: 21 core + 7 reference pages). Filenames are `docs_ModelY_ServiceManual_2025_en-us_GUID-<UUID>.html.json`.
- **Re-crawl if needed:** `node tools/crawl_tesla_manual.cjs` (Playwright; BFS from the manual index; in-scope links only).
- **Schema and parsing gotchas** (rawHtml 200 k cap clips only nav; breadcrumbs always empty; links dominated by sidebar TOC; GUID in filename = DITA topic id, so See-X cross-refs resolve to filenames) are documented in `docs/distilled/tesla-corpus-notes.md` — read it before writing any ingestion code.

## Key constraints

- **Demo goal:** click a symptom or component, see the connected fault/check/procedure graph with real manual metadata (FRT, correction codes, torque, warnings). Small, hand-verifiable, self-contained — not a full product.
- The manual has **no symptom→cause trees**; the symptom/fault/check layer is hand-authored by Elastic Engineering. Keep it in a separate overlay file, clearly separated from Tesla-derived data (provenance matters for the pitch).
- Serving target is the Mac mini "homeserver". **Ports 3000 and 8000 are already taken there.**
- Keep the stack demo-lean (static site + build script first); the research docs describe production stacks (JanusGraph, Strapi, Neo4j, Dataverse) — those are context, not requirements.
- Origin is `mini:repos/graphical-troubleshooter.git`; commit/push only when asked.
