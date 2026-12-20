# Knowledge Base Content Structure

Source: Knowledge Base Content Structure.docx (Apr 2025)

Goal: mimic a traditional CCMS (component content management system) — Manual → Procedure → Task → Step — on Microsoft Power Platform, without a dedicated CCMS product, and later link it to the graphical machine-diagnostics diagram.

## Core entities and relationships

Four content layers, hierarchical in concept but **many-to-many at every layer**:

| Layer | Contains | Reuse example |
|---|---|---|
| Manual | Procedures | a "General Safety" procedure appears in multiple manuals |
| Procedure | Tasks | "Assemble Module C" used in both installation and maintenance procedures |
| Task | Steps | "Remove bolt B with torque X ft-lbs" appears in multiple tasks |

Requires a **component-based data model**: each item stored once, referenced by higher-level items. Content is never replicated.

## Data store options

| | Option A: Dataverse | Option B: SharePoint Lists |
|---|---|---|
| Structure | Custom tables per entity; native N:N relationship tables | One list per entity; lookup columns or intermediate "join" lists (e.g. ProcedureTask list with Procedure ID + Task ID + display order) |
| Versioning | Version fields or built-in Dataverse auditing (who/what/when) | SharePoint list versioning (e.g. "Step #54 changed from 'torque to 10Nm' to 'torque to 12Nm' on 3/1/2025") |
| Pros | Good Power Apps synergy, easy author front-end, built-in security roles and compliance | Familiar; basic M:N works via join lists |
| Cons | Requires Power Apps Premium licensing; more advanced setup | Weaker relational logic; clunky reference-building UX without a custom front-end (Power Apps or SPFx) |

Recommendation: **Dataverse** for easy many-to-many; SharePoint requires join lists.

## Data model

Entity tables:

- **Manuals**: ManualID (PK), Title, Description, Revision
- **Procedures**: ProcedureID (PK), Name, Summary, Revision
- **Tasks**: TaskID (PK), Name, Purpose, Revision
- **Steps**: StepID (PK), ActionText (e.g. "Remove bolt B"), MediaLinks (images/instructions), SafetyNote, Revision

M:N link tables, each carrying **DisplayOrder** so the same child can have a different order under each parent:

- **ManualProcedureLink**: ManualID (FK), ProcedureID (FK), DisplayOrder
- **ProcedureTaskLink**: ProcedureID (FK), TaskID (FK), DisplayOrder
- **TaskStepLink**: TaskID (FK), StepID (FK), DisplayOrder

## Authoring in Power Apps

- Single authoring app (Canvas or Model-driven): view/add/edit each entity, link via join tables, manage DisplayOrder (integer field or drag-and-drop UI).
- Model-driven + Dataverse gives out-of-the-box forms and subgrids for relationships; Canvas/SharePoint needs custom gallery screens + patching (e.g. task list per procedure with an "Add Task" button).
- **Step reuse**: steps live in a library (e.g. "Measure voltage at contact C is 24V +/- 5%" as single item ID 123); the "Add Step" UI offers create-new or search-existing, preventing duplicated content.
- **Versioning/approvals**: Revision field incremented on change (or new item referencing the old one); Power Automate flows route changes to a manager for regulatory approval; alternatively rely on Dataverse auditing / SharePoint versioning automatically.

## Presenting to end-users

- **As a document**: fetch Procedures → Tasks → Steps in order, stitch into a PDF or SharePoint page; Power Automate pulls items, formats via an HTML template, creates the PDF.
- **Graphical UI**: a PCF control displaying tasks in a flow diagram, querying the underlying relationships — parallels the existing plan for electrical/mechanical node-edge diagrams, with Steps/Tasks overlaid.
- **Standard reading view**: Manual → Procedure → task list; clicking a task expands its steps.
- **Machine-diagram integration**: each Step/Task can reference a component in the separate "system circuit" / mechanical-part data. Clicking a node in the circuit diagram retrieves the relevant steps/tasks from this CCMS structure — via a Power Apps custom control or SPFx web part calling the data model in real time.

## Copilot assistance

- **Power Platform Copilot**: generate the initial Dataverse schema from a description ("Create tables for Manuals, Procedures, Tasks, Steps, each with Name, Revision, and many-to-many relationships…"), then refine with fields like DisplayOrder, Approver.
- **Microsoft 365 Copilot**: draft/summarize step or task text (e.g. generate a description for "Remove Bolt B with torque 10Nm" from existing daily logs).
- **Power Automate Copilot**: scaffold flows, e.g. "When a new Step is created in Dataverse, send a message to the #ServiceEngineers channel in Teams for review."

## Implementation sequence

1. Define entities and minimal fields (Name, Revision, Summary, …).
2. Choose data store — Dataverse (recommended) or SharePoint with join lists.
3. Build the authoring UI in Power Apps (link Steps→Tasks→Procedures→Manuals).
4. Implement versioning (Revision field or built-in versioning/audit logs).
5. Create the end-user view (separate Power App or SharePoint page, Manuals → … → Steps).
6. Apply Copilot for drafting text and approval flows.
7. Integrate with graphical diagnostics: circuit/mechanical diagram with **BFS or node/edge logic**, embedding references to tasks/steps in the diagram and vice versa.

## Bottom line

Dataverse or SharePoint stores each content type as a separate entity with join tables; every item is authored once and reused across parents; Power Apps is the authoring interface; Power Automate handles approvals, revision increments, and PDF generation; Copilot cuts manual effort on schema, text, and flows. Result: a component-based CCMS-style knowledge structure in one consistent environment, extendable into the graphical machine diagnostics.
