# Sales Pitch, Graph Rationale, and Service Engineering Theory

Source: Sales Pitch.docx, Why should we use Graphs.docx, service-engineering-theory/Service Engineering theory books.docx (Apr 2025)

## Sales Pitch (value proposition)

Note: NotebookLM-generated pitch, drawing on the project's other planning docs (requirements, KB content structure, Python MVP architecture, graph UI for circuit diagrams, self-hosted open-source project plan, tech stack, "Why Graphs" note).

### Problem
- Medical devices (MRI, CT, linacs, life support) are complex hardware + software + network integrations; troubleshooting causes prolonged downtime with direct patient-care and cost impact.
- Current practice: hundreds-of-pages manuals, scattered knowledge, heavy reliance on scarce individual expertise; issues often not resolved on the first visit.

### Solution
- Visual, navigable representation of device architecture — technicians explore the system graphically instead of paging through manuals.
- Context on demand: selecting a component surfaces its specifications, historical performance data, and the exact diagnostic steps / repair procedures for that part.

### Claimed benefits
- Faster diagnosis and repair → reduced downtime.
- Higher first-visit fix rate → fewer repeat calls, less travel cost, lower overall maintenance cost.
- Training / knowledge-transfer tool: faster onboarding of new technicians, less dependence on scarce experts, more consistent service quality.
- Market framing: medical equipment maintenance market is large and growing with device sophistication; manufacturers' pain points are equipment complexity, knowledge access, and service execution.

## Why Graphs?

- Open research prompt in the source: evaluate implementing the service-engineering knowledge base on the **Wolfram Mathematica enterprise platform / System Modeler** (wolfram.com/system-modeler).
- Core model: graph node theory — nodes = parts/components; edges = how parts are linked or interact (signals, power, fluids).
- Canonical example — **linear accelerator (linac)** for radiation therapy:
  - Nodes: power supply, beam control module, cooling system, patient safety interlock.
  - Edges: signal, power, and fluid flows between them.
  - Failure workflow: cooling system fails → click that node → instantly see every connected part (temperature sensor, cooling fans, power circuit) to localize the fault — analogy: GPS showing all roads connected to a location.
- Stated benefits of graph modeling:
  - Faster diagnosis
  - Easier training for new staff
  - Visual record of system interconnections
  - Enables software to predict failures before they happen (predictive maintenance)
  - Turns complex machines into interactive maps — easier to understand, maintain, and fix.

## Service Engineering Theory — Reading List

Context: recommendations for a founding member of a field service engineering team at a medical imaging device company; foundation for organizing ideas and workflows.

| Book | Author | Relevance |
|------|--------|-----------|
| The Intentional Field Service Engineer (2nd ed.) | Bruce A. Breeden | Field Service 7(SM) program — seven critical FSE skills; actionable items per chapter |
| Introduction to Biomedical Engineering Technology (4th ed.) | Laurence J. Street | Diagnostic/treatment device theory of operation, anatomy/physiology, real-life BMET scenarios |
| Medical Device Technologies: A Systems Based Overview Using Engineering Standards (2nd ed.) | Gail D. Baura | Systems-based overview: technical operation + clinical needs + regulatory + historical context |
| Service Science: The Foundations of Service Engineering and Management | — | Service systems lifecycle: marketing, engineering, delivery, quality control, management, sustainment |
| Service Systems Engineering and Management | — | Models and solution methods for design, control, operations, and management of service enterprises |
