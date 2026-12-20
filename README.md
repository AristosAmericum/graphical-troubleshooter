# graphical-troubleshooter

Demo for the Elastic Engineering graphical knowledge-base product idea: an interactive, graph-based troubleshooting tool for field service engineers. Instead of paging through a several-hundred-page service manual, a technician clicks a symptom or component in a diagram and gets the connected faults, checks, and repair procedures — with real metadata (flat-rate times, torque specs, warnings, cross-references).

The example domain is the **Tesla Model Y 2025 service manual** (openly published by Tesla at service.tesla.com), specifically the LH door cluster (exterior door handles + door glass and regulators). The product concept and research behind it are medical-device oriented; Tesla data is used because it is public, rich, and structurally identical to the problem.

## Why graphs

Service manuals are already a graph pretending to be a book: procedures reference other procedures ("See Window Regulator Motor (Remove and Install)"), wrapper R&R pages delegate to worker R&I pages plus follow-up recalibrations, components connect to neighboring components, and symptoms map to candidate faults. Flattened into pages, a technician re-derives those links by memory and search. Stored as nodes and edges, fault localization becomes traversal: click the failed component, see everything connected; click the symptom, see the candidate causes ranked with the checks that discriminate between them and the exact procedure for each. The same structure later supports first-time-fix metrics, training, and predictive maintenance — see `docs/distilled/pitch-why-graphs-theory.md`.

## Repo layout

| Path | Contents |
|---|---|
| `README.md` | This file |
| `CLAUDE.md` | Claude Code guidance for this repo |
| `docs/DEMO-PLAN.md` | Concrete plan for the first demo — data subset, data model, ingestion, UI, serving, milestones |
| `docs/distilled/` | Distilled markdown versions of the research — the working references |
| `tools/crawl_tesla_manual.cjs` | Playwright BFS crawler for the Tesla service manual (re-crawl capability) |

The crawled Tesla corpus (221 files, 98 MB) is **not** in this repo. It lives at `/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual/`; `docs/distilled/tesla-corpus-notes.md` maps it and names the exact demo-subset files.

## Provenance

This project was extracted from the `claudeExplore` repo at commit `dcb9470` into a standalone repository (origin: bare remote on the Mac mini "homeserver"). The research `.docx` corpus, distilled notes, and crawler originated there; the raw Tesla corpus deliberately stayed behind in `claudeExplore` to keep this repo small.

## Where to start

`docs/DEMO-PLAN.md` — the chosen sample, data model, ingestion pipeline, UI stack, and phased milestones.
