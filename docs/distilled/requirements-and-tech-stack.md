# GDKB Requirements & Tech Stack — Distilled

Source: "Graphical Knowledge Base Application Requirements.docx" and "Report on Graphical Knowledge Base Tech Stack Exploration.docx" (Apr 2025)

## System Overview

- **Name:** Graphical Diagnostic Knowledge Base (GDKB).
- **What it is:** Interactive node/edge circuit schematics + unified service knowledge (procedures, logs, metadata, device history) for technicians troubleshooting complex medical equipment. Integrates with an existing CCMS/doc system, device logs, and potentially CRM/EAM/IoT. All service actions (including multimedia) are documented and fed back into the knowledge base and formal procedures.
- **Primary goal:** Reduce downtime via fast fault isolation, standardized repair procedures, real-time log references, and integrated compliance tracking.

## Functional Requirements

### Graph Modeling & Visualization

| ID | Requirement |
|----|-------------|
| FR-G1 | Parse CAD/ECAD or netlist files into an electrical graph model; auto-detect nodes (components, junctions) and edges (wires, signals) with metadata (voltage, part number); optional manual editing/annotation of imported graph. |
| FR-G2 | Store graph in a graph DB supporting traversal (BFS, DFS, shortest path); search nodes by attributes (name, ID, location); API/query interface for advanced ops (subgraph extraction, fault-tree construction). |
| FR-G3 | Interactive schematic UI: zoom, pan, select nodes/edges. Node select → metadata (part details, location, procedures); edge select → signal/wiring details. Highlighting (e.g., power rail, path Node A → Node B). |
| FR-G4 | Notes/flags on components/edges (e.g., "tested voltage: 0V") stored in a shared repository; optional real-time multi-user collaboration / shared diagnostic sessions. |

### Knowledge & Content Management

| ID | Requirement |
|----|-------------|
| FR-K1 | Link nodes/subsystems to CCMS-managed procedures/docs; embed or link data modules (DITA, S1000D, PDF); respect CCMS user permissions. |
| FR-K2 | Author/update troubleshooting steps and SOPs (via CCMS or internal editor); SOP changes are version-controlled and reviewed — only validated procedures appear in the KB. |
| FR-K3 | Fault-isolation / decision-tree guides referencing the circuit graph; users follow structured diagnostic paths and record steps taken; optional ML to suggest probable fault locations from partial symptoms. |
| FR-K4 | Ingest device logs (session, motion, PLC, treatment logs — scrubbed of PHI) and associate them with graph components/events; view recent errors per component in the UI; logs live in a time-series or relational store, linked via component IDs and timestamps. |
| FR-K5 | Service event recording: checklists, photos, videos/audio, text summaries. Each event linked to device (serial/unique ID), circuit component(s), date/time, and technician user ID. Must support offline/low-connectivity capture with later sync. Records taggable for reuse: formal procedure updates (after validation/approval) and "lessons learned" repository. |
| FR-K6 | Attach recorded media (photos, videos, notes) to sections of official procedures or proposed revisions; optionally auto-suggest procedure updates when an attachment reveals a missing/outdated step. |

### Device History & Compliance

| ID | Requirement |
|----|-------------|
| FR-D1 | Per-device history of diagnostic sessions, repairs, logs; every KB action (notes, procedures executed, parts replaced) timestamped and linked to user ID. |
| FR-D2 | Immutable audit trail of procedure changes, circuit annotations, and user activity (who accessed what); compliance reports / exportable logs (PDF/CSV) for regulatory inspections; audit captures who uploaded/modified any multimedia or checklist entry. |
| FR-D3 | Treatment logs anonymized / PHI-stripped before ingestion; no patient-identifying data stored or displayed in diagnostic views. |

## Non-Functional Requirements

- **Performance/Scalability:** Target 1,000–10,000 nodes per circuit graph (NFR-P1); graph traversals (BFS, shortest path) respond in under ~2s typical (NFR-P2); log pipeline scales to M entries/day/device — peak to be defined (NFR-P3).
- **Security:** Corporate SSO integration (NFR-S1); edit/annotate restricted to authorized users, others read-only (NFR-S2); TLS 1.2+ for all data in transit — UI ↔ backend ↔ CCMS ↔ log store (NFR-S3).
- **Reliability:** ≥ 99.5% uptime (SLA-dependent) (NFR-R1); backup and disaster recovery for annotations, logs, device history (NFR-R2).
- **Maintainability:** Plug-in/API-based integration with additional external systems (CRM, ERP, EAM) with minimal rework (NFR-M1); code and config documented and version-controlled, extensible to future ML modules (NFR-M2).
- **Data storage:** Large multimedia (photos, short videos) uploaded with minimal latency; offline capture queues media/checklists for sync when online.

## Regulatory & Compliance

| ID | Requirement |
|----|-------------|
| RR-1 | ISO 13485 / FDA QSR alignment: structured per-device service records for audit traceability; development lifecycle per IEC 62304 (risk-based); electronic records and e-signatures per 21 CFR Part 11. |
| RR-2 | E-signature with user authentication for high-criticality actions (final procedure approval, declaring machine "fit for service"); signatures non-repudiable (timestamped, hashed). |
| RR-3 | HIPAA (or local privacy law) de-identification of any logs with patient data; residual personal data access restricted to authorized individuals. |
| RR-4 | Procedure changes suggested by field data must pass formal validation (review, approval, e-signatures) before becoming canonical in the CCMS. |

## Integration Requirements

| ID | Requirement |
|----|-------------|
| IR-1 | CCMS connection via REST or SOAP API (or embedded viewer) for official procedures and part catalogs; references stored as unique IDs/URIs to stay in sync as docs update. |
| IR-2 | Log pipeline from a time-series DB or log aggregator (e.g., Kafka, Splunk, custom ingestion); parse error codes, timestamps, device IDs to link log entries to graph nodes. |
| IR-3 | Export diagnostic session histories (components tested, notes, resolution) as PDF, CSV, JSON for reporting or regulatory submission. |
| IR-4 | Enterprise IdP integration (Active Directory, Okta) for SSO and role-based access. |

## Usability Requirements

- **UR-1 Technician-focused UI:** Clean layout grouping graph navigation, logs, procedure links, service-event recording; essential actions one or two clicks away. Subsystem/hierarchy zoom views; filters to show only selected voltage lines or signal types (e.g., power supply, interlocks). Toggleable color overlays for voltage levels, fault statuses, subsystem boundaries.
- **UR-2 Annotation & documentation:** Easy add/edit/remove of node/edge notes with user/time metadata. Interactive checklists (standard or ad-hoc) with auto-recorded step completion times. One-button voice recording (pause/resume/finalize) attached to the service event; audio stored in standard formats (MP3, WAV) tied to device ID, date/time, user ID. Photo/video attachments with basic labeling/tagging.
- **UR-3 Mobile/tablet:** Responsive design (desktop/laptop/tablet); touch gestures (pinch-zoom, drag) for graph navigation; one-tap voice recording and camera on mobile; offline/low-connectivity mode with local caching and auto-sync plus a clear online/offline indicator.
- **UR-4 Contextual guidance:** Tooltips/context help on graph elements and controls; optional first-time-user walkthrough. If a rules engine or ML is integrated, UI highlights recommended next steps / trouble points. Search box locating components by name/ID — selecting a result centers the graph on it and surfaces linked logs, procedures, and notes in a panel/pop-up.
- **UR-5 Accessibility & i18n:** WCAG minimum contrast; keyboard navigation where feasible; UI text stored translatable for multi-language support; optional/future speech-to-text transcription of voice summaries for search and accessibility.

## Tech Stack Exploration (Report Summary)

Context: five planning docs analyzed (Implementation Roadmap; Knowledge Base Content Structure; Application Requirements; "Making a Graph UI for circuit diagrams"; "Why should we use Graphs"). Content model: **Manuals → Procedures → Tasks → Steps**. Original roadmap targeted a **Microsoft ecosystem**; the exploration pivoted to a **self-hosted open-source stack**. Assumption confirmed: eCAD diagrams can be exported in a machine-readable format.

### Selected Open-Source Stack

| Role | Tool |
|------|------|
| Headless CMS (structured KB content) | **Strapi** |
| Graph database (circuit connectivity) | **JanusGraph** |
| Interactive graph visualization (front-end JS) | **Sigma.js** |
| Version control of content / workflow | **Git** (hosted on GitLab or Gitea) |
| Data pipeline / workflow orchestration | **Apache Airflow** |

### Required Custom Integration Layers

1. **eCAD ingestion → JanusGraph:** Custom pipeline parses machine-readable eCAD export → transforms to nodes/edges with properties → loads via Gremlin API, BulkLoader, or client libraries; Airflow orchestrates.
2. **Strapi ↔ JanusGraph sync:** Cross-reference IDs stored in both systems; sync via Strapi webhooks (event-driven) or Airflow batch jobs; a custom service/API layer manages create/update/delete of linkages.
3. **Strapi ↔ Git versioning/workflow:** Export Strapi content as Markdown/JSON, commit to a Git repo; automate export + commit; use branches and merge requests as the content-approval workflow; ensure the "published" Git version is what the front-end/Strapi serves.
4. **Front-end (Sigma.js):** Fetches graph structure/properties from JanusGraph and linked KB content from Strapi; transforms both into Sigma.js format; click/hover interactions surface Strapi content; a **BFF (Back-end for Front-end) service** recommended to simplify this.
5. **Airflow as central orchestrator:** DAGs for eCAD ingestion, Strapi-Git sync, and content validation/publishing; custom operators/tasks to call each component's APIs and scripts.

**Trade-off noted:** the open-source stack requires custom development for all integration layers, in exchange for a flexible foundation outside a proprietary ecosystem.
