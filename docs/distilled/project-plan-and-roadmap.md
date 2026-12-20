# GDKB Project Plan & Implementation Roadmap (Distilled)

Source: "Project Plan_ Self-Hosted Open-Source Graphical Knowledge Base (GDKB).docx" and "Implementation Roadmap.docx" (Apr 2025)

**Goal:** A self-hosted Graphical Diagnostic Knowledge Base (GDKB) — interactive circuit schematics linked to structured service knowledge for efficient equipment troubleshooting.

**Important divergence:** the two source documents assume *different* tech stacks. The Project Plan is fully open-source/self-hosted; the Implementation Roadmap is Microsoft 365 / Azure. Both share the same core architecture: a structured CCMS content model (Manual → Procedure → Task → Step, plus Components) linked bidirectionally to a graph of machine components, rendered as an interactive front-end with lazy loading.

| Concern | Project Plan (open-source) | Implementation Roadmap (Microsoft) |
|---|---|---|
| CMS / content store | Strapi | Power Apps over Dataverse or SharePoint + join lists |
| Graph database | JanusGraph (storage: Cassandra/HBase; index: Elasticsearch/Solr) | Cosmos DB Graph or custom Dataverse tables |
| Graph visualization | Sigma.js (framework optional — React/Vue not required) | PCF / SPFx web part |
| Versioning / approval | Git (self-hosted GitLab/Gitea), branches + merge requests | Revision field + released/draft status; Power Automate approval flows, e-signatures |
| Orchestration / automation | Apache Airflow (DAGs, custom operators/hooks) | Power Automate flows, Azure Functions |
| AI | Open-source AI/ML libs (transcription, summarization, predictive maintenance) | M365 Copilot + Azure Cognitive (Speech) |
| Monitoring | Prometheus, Grafana, ELK | Usage logs and performance metrics |

## Project Plan — open-source stack (7 phases)

Durations left as estimates throughout (no dates given).

- **Phase 1 — Planning & Setup:** finalize functional/non-functional requirements and user stories (navigate graph, access procedures, search components); define performance metrics for graph loading, querying, content retrieval. Data modeling: Strapi Content Types (Manual, Procedure, Task, Step, Component) with fields/relationships; JanusGraph model with vertex types (components, test points, connections) and edge types (wires, signal flow), properties extracted from eCAD; cross-linking by storing JanusGraph IDs in Strapi (or vice versa). Infrastructure: separate instances for DB, CMS, Airflow, and front-end; networking, firewalls, access control, backups. Install Strapi, JanusGraph + storage/index backends, Airflow, self-hosted Git.
- **Phase 2 — Knowledge Base & Versioning:** implement Strapi Content Types + relationships, auth/authorization, admin customization. Strapi→Git sync layer: export content via Strapi API as structured JSON per entry; auto-commit/push on change via Strapi webhooks; handle create/update/delete. Authoring workflow via Git branches and merge requests; document it for tech writers.
- **Phase 3 — Graphical Diagnostics:** implement JanusGraph vertex/edge labels + property indexes for frequent queries. eCAD ingestion pipeline: parser for the machine-readable eCAD export format → transform to graph model → load via Gremlin or BulkLoader, with error handling and logging. Front-end: Sigma.js integration, fetch a small test subset first, render nodes/edges, basic zoom/pan. Optional back-end Graph Querying API if direct front-end JanusGraph access is undesirable (security/complexity).
- **Phase 4 — Integration & Orchestration:** Airflow DAGs for eCAD ingestion, Strapi-Git sync, validation/reporting; custom operators/hooks as needed. Strapi↔JanusGraph sync beyond ID storage (real update/delete logic), via DAG or webhook-driven service. Front-end integration: clicking a component node shows its Strapi details and related procedures. Interactive features: highlight neighbors on hover, search-and-center, graph filtering, side UI for linked content. Integration testing across all five link points (ingestion, Git versioning, Strapi-JanusGraph links, front-end fetch, DAG runs).
- **Phase 5 — Advanced (optional):** AI (audio-note transcription, procedure summarization, predictive maintenance from device logs + graph structure); connectors to device logs, CRM, EAM, IoT platforms; cross-store search (Strapi content + JanusGraph properties) and advanced graph filtering.
- **Phase 6 — Testing & Refinement:** unit/integration/system testing; load and performance testing of JanusGraph queries, Strapi API, and graph rendering with large datasets; UAT with technicians and technical writers, feedback-driven changes.
- **Phase 7 — Deployment & Operations:** production deploy + security checks; monitoring (Prometheus/Grafana/ELK); backups for Strapi DB, JanusGraph data, Git repo; update/patch plan; user manuals and training.

## Implementation Roadmap — Microsoft stack (6 phases)

- **Phase 1 — Requirements & Data Modeling:** interview stakeholders (service engineers, tech pubs, IT); research similar diagnostic platforms — noting best practices for **BFS logic** and CCMS structure; requirements doc with scope, success metrics, constraints. CCMS entities Manual/Procedure/Task/Step with **many-to-many links** and metadata (Revision, Title, DisplayOrder); choose Dataverse vs. SharePoint + join lists for long-term scalability.
- **Phase 2 — Knowledge Base & CCMS:** Power Apps authoring app with CRUD forms; drag/drop or selection UI to **reuse existing Steps across multiple Tasks**; Revision field on every item. Power Automate approval routing; released-vs-draft status; documented approve/revert process. Import existing Tech Pubs PDFs/manuals, bulk-load standard steps/tasks, tag with metadata (manual type, subsystem) for findability.
- **Phase 3 — Graphical Diagnostics (BFS & partial loading):** node/edge storage in Cosmos DB Graph or Dataverse; component fields (electrical or mechanical) with wire/adjacency references; indexing/partitioning strategy for BFS performance. PCF/SPFx prototype: show top-level subsystems, node selection lazy-loads children, side panel shows related CCMS tasks/steps. BFS/pathfinding queries (Azure Functions or local) highlight paths to suspect components; "zoom deeper" loads subcomponents/mechanical assemblies; optimize via alpha-beta-style pruning or caching for large circuits.
- **Phase 4 — Copilot & AI:** content in M365 (SharePoint/OneDrive) so Copilot can index it; Copilot summarizes procedures/daily logs into new Steps; author prompting guidance. Power Automate flow monitors a "Daily Logs" library → Copilot drafts a Step/Task → approval step finalizes. Azure Speech transcribes field video/audio → transcripts in SharePoint → Copilot parses into structured Steps/Tasks.
- **Phase 5 — Testing & UAT:** integration tests on BFS queries, partial loading, data flows; verify version-control logic and e-signature approvals; UAT with field engineers and tech pubs on real tasks (performance, UI clarity, data accuracy).
- **Phase 6 — Deployment & Refinements:** deploy Power Apps + SPFx; docs/training; go-live readiness (compliance, sign-offs, data security). Post-deploy: monitor BFS/partial-load/Copilot metrics, fix bottlenecks, plan next-year enhancements (predictive maintenance, deeper AI analysis).

## Cross-cutting decisions to carry forward

- Content model is fixed in both plans: **Manual → Procedure → Task → Step (+ Component)**, with step reuse across tasks and per-item revision tracking.
- Graph model: vertices = components/test points/connections; edges = wires/signal flow; properties sourced from **eCAD exports** via an ingestion pipeline.
- UX pattern in both: interactive schematic + **partial/lazy loading** (top-level subsystems first, drill down on demand) + side panel of linked procedures; click component → its docs.
- Diagnostic core: **BFS/pathfinding to highlight paths to suspect components**, with pruning/caching for large circuits.
- Governance in both: draft vs. released states, formal approval, documented revert path.
- AI capture loop in both: field audio/video → transcription → summarization into structured Steps, plus daily-log-to-Step conversion with human approval.
