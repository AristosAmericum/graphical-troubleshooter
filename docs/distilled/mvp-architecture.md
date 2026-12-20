# Service Engineering Knowledge Base — MVP Architecture (Python)

Source: MVP Architecture_ Service Knowledge Base_.docx (Apr 2025)

## Purpose & Scope

- Proof-of-concept MVP: a centralized platform for service engineers/technicians that integrates three data sources — **FMU simulations** (system behavior), a **knowledge graph** (structure, faults, procedures), and **Salesforce CRM** (operational data: cases, assets, customers).
- Goal is to validate technical feasibility of the integration and demonstrate value via one key use case. Explicitly out of scope: feature completeness, UI polish, production readiness.
- Problem addressed: service info is siloed across simulation tools, documentation repos, and operational databases; technicians manually collate it, causing inefficiency and errors.
- Python chosen for its mature ecosystem covering FMU interaction, graph management, Salesforce REST clients, and rapid web-app frameworks, plus suitability for rapid prototyping.

## Architecture: Five Components

### 1. FMU Interaction Module

- Loads, parameterizes, executes, and extracts results from FMUs (FMI standard; versions 1.0/2.0/3.0).
- API exposed to Logic Layer: `load_fmu(path) -> FMUInstance`, `set_parameters(fmu_instance, params)`, `simulate(fmu_instance, start_time, end_time, step_size=None) -> SimulationResults`, `get_results(...) -> pd.DataFrame`.
- Must parse `modelDescription.xml` for capabilities/variables/parameters.
- **Recommendation: FMI Co-Simulation interface for MVP** (FMU bundles its own solver — simpler); Model Exchange deferred to future iterations.
- Abstract FMI/C-API details behind a Pythonic interface; robust error handling for load failures, invalid parameters, convergence problems.
- **Noted challenge — Modelica annotations**: FMUs from Modelica tools (Wolfram System Modeler, Dymola, OpenModelica) may embed rich metadata (docs, links, versions, service-relevant data) in annotations. Python-library support varies; evaluate during library selection, defer if complex — a noted MVP limitation.

### 2. Knowledge Graph Module

- Central semantic hub/index: stores components, interconnections, failure modes, documents, and links to FMUs and Salesforce records. Relationship-based querying (e.g., "all procedures for components connected to a pump") is the key differentiator vs. relational DBs.
- MVP schema:
  - **Nodes**: `Component` (name, type, serial_number), `Document` (title, url, document_type), `Fault` (description, symptoms), `SalesforceRecord` (record_id, record_type), `FMU` (fmu_path, fmi_version).
  - **Edges**: `connected_to` (Component↔Component), `has_procedure` (Component/Fault→Document), `exhibits_fault` (Component→Fault), `related_salesforce_record` (Component/Fault→SalesforceRecord), `simulated_by` (Component→FMU).
- Query API: `find_component(name|component_id)`, `get_connected_components(component_id, relationship_type='connected_to')`, `get_procedures(component_id)`, `find_related_cases(component_id)`, `get_fmu_for_component(component_id)`.
- API must abstract the backend (in-memory vs. external DB) so it can be swapped without touching the Logic Layer.

### 3. Salesforce API Connector Module

- Bridges to Salesforce REST API; MVP focus is retrieval (case histories, asset details via serial numbers, customer info). Library supports full CRUD if needed later.
- Authentication options:
  - **Username/Password/Security Token** — simplest; less secure; **MVP recommendation** if security implications are managed within POC scope.
  - **OAuth 2.0** (Web Server / User-Agent flow) — industry standard, preferred long-term; overkill for initial MVP.
  - **JWT Bearer Flow** — server-to-server; needs Connected App + private keys/certs.
  - Design the auth logic behind an abstraction so upgrading to OAuth/JWT requires no external-API refactor.
- Queries via **SOQL**; JSON responses parsed to Python dicts/lists.
- API: `connect_salesforce(credentials)`, `query_salesforce(connection, soql_query)`, `get_case_details(connection, case_id)`, `get_asset_by_serial(connection, serial_number)`.
- Error handling required for network issues, auth failures, malformed SOQL, and Salesforce API rate limits.

### 4. Basic Web Application Layer (UI)

- Minimalist UI: search input; results area (component details from KG, procedure/document links, Salesforce cases — Case Number/Subject/Status; FMU-available indicator); a "Simulate Failure Scenario" button that activates when an FMU is linked; simple time-series plot area for simulation results.
- **Technology: Streamlit strongly recommended** — pure-Python widgets, no front-end (HTML/CSS/JS) skills needed, fast dev cycle, built-in plotting, Streamlit Community Cloud deployment. Alternatives rejected for MVP: Dash (more customizable, steeper learning curve, Plotly/React), Flask (flexible but more boilerplate), Django (overkill).
- UI is deliberately just a window into the backend; validation value lives in backend integration.

### 5. Central Logic Layer (Orchestrator)

- Mediates all UI↔backend interaction: interprets requests, invokes backend modules via their Python APIs only, transforms data (e.g., extracting a serial number from KG results to feed a Salesforce query), aggregates multi-source results for display.
- Implemented in standard Python (classes per workflow or procedural functions); no framework needed. `asyncio` considered for long-running simulations/concurrent calls but likely overkill for MVP.
- Key architectural benefit: decouples UI from backend implementations, enabling e.g. an in-memory→Neo4j KG swap with minimal impact.

## Data Flow Example: Technician Component Lookup ("Pump P-101")

1. Technician searches "Pump P-101" → UI calls Logic Layer `get_component_info(component_name=...)`.
2. Logic Layer → KG: `find_component(name=...)` returns `component_id`, properties (serial_number, type), links (procedures, faults, `fmu_path`).
3. Logic Layer → KG: `get_connected_components(...)`, `get_procedures(...)`.
4. Logic Layer → Salesforce, keyed on serial number from the KG: `SELECT CaseNumber, Subject, Status FROM Case WHERE Asset.SerialNumber = '{serial_number}' ORDER BY CreatedDate DESC LIMIT 5`.
5. Logic Layer aggregates KG + Salesforce results into a unified structure → UI renders details, connections, procedure links, recent cases; activates "Simulate Scenario X" if `fmu_path` exists.
6. Optional simulation: UI → Logic Layer `run_simulation(component_id, scenario_name)` → KG lookup of FMU path + scenario params (params may also live in the KG) → FMU module `load_fmu` / `set_parameters` / `simulate` → Logic Layer processes results → UI plots time series.

Critical implementation points: **consistent identifiers (serial numbers) linking KG↔Salesforce**; performance bottlenecks (complex graph queries, long FMU runs, Salesforce latency); clear stable inter-module APIs. The KG's role as central index is what enables the integrated query.

## Recommended Python Stack

| Component | Primary library | Justification | Alternatives considered |
|---|---|---|---|
| FMU Interaction | **fmpy** | Actively maintained; FMI 1.0/2.0/3.0; Co-Sim & Model Exchange; cross-platform; GUI/CLI/Jupyter utilities; simpler API | PyFMI (needs FMI Library, less active, FMI 1.0/2.0 only); direct CFFI/ctypes (too low-level) |
| Knowledge Graph (in-memory) | **networkx** | Pure Python, easy MVP setup, mature, good for prototyping traversal | RDFLib (RDF/SPARQL focus); custom dict structure |
| Knowledge Graph (external DB) | **neo4j** official driver | Persistence, scalability, Cypher; Python >= 3.7; works with local or AuraDB | py2neo (community); JanusGraph/ArangoDB (less mature Python ecosystems) |
| Salesforce Connector | **simple-salesforce** | Widely used; handles auth (user/pass/token, OAuth, JWT), SOQL/SOSL, CRUD, Bulk API | Raw `requests` (much more effort) |
| Web UI | **streamlit** | Rapid data-app dev, pure Python, built-in widgets/plots/deployment | Dash, Flask, Django |
| Logic Layer | Standard Python | Plain classes/functions | asyncio if concurrency ever needed |

Supporting utilities: **pandas** (FMU time-series, Salesforce data), **numpy**, **requests** (custom HTTP), **python-dotenv** (credentials, e.g. AuraDB), **lxml** (if deeper `modelDescription.xml`/annotation parsing needed), **PyYAML** or `configparser` (config).

## Knowledge Graph: In-Memory vs. External DB Trade-off

| Criterion | In-Memory (NetworkX) | External DB (Neo4j) |
|---|---|---|
| Simplicity (setup & dev) | Higher — pure Python, no server | Lower — DB setup/mgmt, learn Cypher |
| Persistence | Manual save/load (pickle/JSON/GraphML) | Inherent, ACID transactions |
| Scalability (MVP scale) | Sufficient if graph fits RAM (~thousands to tens of thousands of nodes/edges) | Handles larger-than-RAM graphs; better growth path |
| Query capability | Imperative algorithms only, no query language | Declarative Cypher for complex patterns |
| Data complexity | Developer discipline only | Schema constraints, indexing, richer types |
| Setup overhead | Minimal | Moderate (install or cloud service) |

**Recommendation**: For a strict MVP demonstrating integration on a few components, **NetworkX is the fastest path**. Choose **Neo4j** instead if persistence is a firm MVP requirement, relationship complexity/data volume is significant, or a scaling path is wanted from the outset — **Neo4j AuraDB free tier** mitigates server-management overhead. Either way, abstract the storage behind the module's API to allow later swapping.
