# Layered Door Inspection (Phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a static browser page where a user peels through the 7 real physical layers of the Tesla Model Y LH front door (grounded in the service-manual See-X chain), with each layer opening real corpus data (FRT, correction code, Mobile-Capable, torque, warnings, live-manual deep link), served on homeserver:8080.

**Architecture:** A deterministic Node build script (`tools/build_graph.cjs`) turns 10 corpus page JSONs plus an Elastic-authored overlay into `data/graph.json` (the same contract phase 2's Sigma view will consume), and a curated `data/layers.json` maps 7 layers to groups in an original Elastic-drawn SVG cutaway. A vanilla-ES-module page renders the cutaway, a peel rail with narration, and a side panel; an optional flag-gated three.js view of a CC-BY community GLB supplies 3D context, with an SVG car-silhouette locator as the always-working default.

**Tech Stack:** Vanilla ES modules + hand-authored inline SVG; Node stdlib only for build/validation; `node --test` for tests; three.js vendored locally *only* if the GLB gate passes; served by `python3 -m http.server` (fully static, offline-capable).

**Spec:** /Users/user/Developer/graphical-troubleshooter/docs/superpowers/plans/2026-08-21-phase1-layered-inspection-SPEC.md

## Global Constraints

- Repo root: `/Users/user/Developer/graphical-troubleshooter`; work on branch `phase1-layered-inspection`.
- IP separation: public/open data only; never employer material (see repo CLAUDE.md).
- Zero Tesla pixels: never fetch, hotlink, or commit any corpus `images[]` URL content; deep-link `source_url` only; no Playwright/browser automation; no re-crawling (the crawler's 1.2 s delay stays untouched — it is simply not run).
- Corpus source is read-only: `/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual/` — copy exactly the 10 GUID files + `_manifest.json` listed in Task 1, nothing else.
- SVG art must be original simplified line art; manual pages may be viewed as reference only — never pixel-trace a Tesla figure.
- Never commit `assets/context/*.glb` (origin `mini:repos/graphical-troubleshooter.git` has no LFS); `assets/context/license.txt` IS committed.
- Commits are local to the branch; **push to origin only with Sam's explicit go-ahead** (Task 12 is gated).
- Serving is static only; homeserver ports 3000/8000 are taken — use 8080, fall back to 8081 after a port check.
- Node ≥ 20 required (`node --version` before Task 2); no npm dependencies except the transient `three` install in Task 11.
- Exact values (GUIDs, FRTs, correction codes) in this plan were extracted from the corpus on 2026-08-21; Task 10 re-verifies them by hand before demoing.

---

### Task 1: Branch, scaffold, and corpus sample

**Files:**
- Create: `package.json`, `.gitignore`, `data/sample/` (10 corpus JSONs + `_manifest.json`)
- Test: verification commands below (no unit tests — file plumbing only)

**Interfaces:**
- Produces: `data/sample/docs_ModelY_ServiceManual_2025_en-us_GUID-*.html.json` (10 files, verbatim copies) consumed by Tasks 2 and 4.

- [ ] Preconditions: `cd /Users/user/Developer/graphical-troubleshooter && git status --porcelain` → expect empty (stash/ask if not), and `node --version` → expect `v20` or higher.
- [ ] Create branch: `git checkout -b phase1-layered-inspection`.
- [ ] Write `package.json` (exact content):

```json
{
  "name": "graphical-troubleshooter",
  "private": true,
  "type": "module",
  "scripts": {
    "test": "node --test tools/ js/",
    "build": "node tools/build_graph.cjs",
    "validate": "node tools/validate_layers.cjs"
  }
}
```

- [ ] Write `.gitignore` (exact content):

```
node_modules/
assets/context/*.glb
.DS_Store
package-lock.json
```

- [ ] Create directories and copy the phase-1 corpus subset (exact command):

```bash
cd /Users/user/Developer/graphical-troubleshooter
mkdir -p data/sample tools/lib js css assets/context
SRC=/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual
for g in \
  GUID-D5F92D7C-D501-48DF-9C55-9ACCB87C959B \
  GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A \
  GUID-800A2FB3-5649-4A79-BF0D-E7EB60207751 \
  GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3 \
  GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE \
  GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591 \
  GUID-B1479C25-E921-47DA-B9DA-228C453BE922 \
  GUID-2DD95E3C-29F3-40C8-8B06-6BDC049197A9 \
  GUID-16C00965-038B-4F9E-8C19-4687F4B59D05 \
  GUID-DCE46D30-A834-4EFF-86AB-5109C021670C; do
  cp "$SRC/docs_ModelY_ServiceManual_2025_en-us_$g.html.json" data/sample/
done
cp "$SRC/_manifest.json" data/sample/
```

  (These are: 1150 section index; closeout panel R&R; regulator mechanism R&R; motor R&R; motor R&I; Window Regulator Recalibrate; door glass R&R (Premium); glass run seal R&R; door handle outer R&I; handle sensor R&R.)
- [ ] Verify: `ls data/sample | wc -l` → `11`; `du -sh data/sample` → roughly 3–6 MB (each raw page carries the repeated sidebar nav; this is the small committed subset CLAUDE.md allows — the 98 MB corpus stays in claudeExplore).
- [ ] Verify one file is intact JSON with the expected title: `node -e "console.log(JSON.parse(require('fs').readFileSync('data/sample/docs_ModelY_ServiceManual_2025_en-us_GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3.html.json','utf8')).title)"` → `Window Regulator Motor - Front - LH (Remove and Replace)`.
- [ ] Commit: `git add package.json .gitignore data/sample && git commit -m "phase1: scaffold + LH front door corpus sample (10 pages + manifest)"`

---

### Task 2: Corpus parsers (TDD)

**Files:**
- Create: `tools/lib/parse.cjs`
- Test: `tools/lib/parse.test.cjs`

**Interfaces:**
- Consumes: fields of one page JSON from `data/sample/` (`textContent: string`, `tables: string[][][]`, `title: string`).
- Produces (all exported from `tools/lib/parse.cjs`, consumed by Task 4):
  - `parseProcedureMeta(textContent: string) -> {mobile_capable: boolean|null, correction_code: string|null, frt_hours: number|null}`
  - `parseCallouts(textContent: string) -> Array<{severity: 'WARNING'|'CAUTION', text: string}>`
  - `parseSeeRefs(textContent: string) -> string[]` (unique "See X (Kind)" titles, first-appearance order)
  - `slugifyTitle(title: string) -> string` (strips ALL trailing parentheticals, kebab-cases)
  - `titleKind(title: string) -> 'R&R'|'R&I'|'Adjust'|'Recalibrate'|'Maintenance'|'Reference'`
  - `parseTorqueTables(tables: string[][][]) -> Array<{description: string, torque: string, tools: string, reuse_replace: string, notes: string}>`
  - `resolveSeeRef(refTitle: string, titleToGuid: Map<string,string>) -> string|null` (exact match, else prefix match `title.startsWith(refTitle + ' (')`)

- [ ] Write the failing test file `tools/lib/parse.test.cjs` (exact content):

```js
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {
  parseProcedureMeta, parseCallouts, parseSeeRefs,
  slugifyTitle, titleKind, parseTorqueTables, resolveSeeRef,
} = require('./parse.cjs');

const SAMPLE = path.join(__dirname, '..', '..', 'data', 'sample');
function page(guid) {
  return JSON.parse(fs.readFileSync(
    path.join(SAMPLE, `docs_ModelY_ServiceManual_2025_en-us_${guid}.html.json`), 'utf8'));
}

test('parseProcedureMeta: closeout panel R&R (real page)', () => {
  const p = page('GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A');
  assert.deepEqual(parseProcedureMeta(p.textContent),
    { mobile_capable: false, correction_code: '1150010502', frt_hours: 0.66 });
});

test('parseProcedureMeta: motor R&R is Mobile Capable', () => {
  const p = page('GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3');
  assert.deepEqual(parseProcedureMeta(p.textContent),
    { mobile_capable: true, correction_code: '1150010032', frt_hours: 0.24 });
});

test('parseProcedureMeta: recalibrate has 8-digit code and 0.05 FRT', () => {
  const p = page('GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591');
  assert.deepEqual(parseProcedureMeta(p.textContent),
    { mobile_capable: true, correction_code: '11500010', frt_hours: 0.05 });
});

test('parseProcedureMeta: absent metadata returns nulls', () => {
  assert.deepEqual(parseProcedureMeta('no codes in this text'),
    { mobile_capable: null, correction_code: null, frt_hours: null });
});

test('parseCallouts: glass R&R has 1 WARNING + 2 CAUTIONs', () => {
  const p = page('GUID-B1479C25-E921-47DA-B9DA-228C453BE922');
  const c = parseCallouts(p.textContent);
  assert.equal(c.length, 3);
  assert.equal(c[0].severity, 'WARNING');
  assert.ok(c[0].text.startsWith('The side impact airbag deployment'));
  assert.equal(c.filter((x) => x.severity === 'CAUTION').length, 2);
});

test('parseSeeRefs: motor R&R sees its R&I worker and Recalibrate', () => {
  const refs = parseSeeRefs(page('GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3').textContent);
  assert.ok(refs.includes('Window Regulator Motor - Front - LH (Remove and Install)'));
  assert.ok(refs.includes('Window Regulator (Recalibrate)'));
});

test('parseSeeRefs: FRT boilerplate (no parenthetical) is not captured', () => {
  assert.deepEqual(
    parseSeeRefs('NOTE: See Flat Rate Times to learn more about FRTs and how they are created.'),
    []);
});

test('slugifyTitle strips all trailing parentheticals', () => {
  assert.equal(slugifyTitle('Door Trim - Front - LH (Remove and Replace)'), 'door-trim-front-lh');
  assert.equal(slugifyTitle('LV Power (Disconnect and Connect)'), 'lv-power');
  assert.equal(slugifyTitle('Window Regulator (Recalibrate) (Maintenance)'), 'window-regulator');
});

test('titleKind classifies procedure kinds', () => {
  assert.equal(titleKind('Window Regulator Motor - Front - LH (Remove and Replace)'), 'R&R');
  assert.equal(titleKind('Window Regulator Motor - Front - LH (Remove and Install)'), 'R&I');
  assert.equal(titleKind('Window Regulator (Recalibrate) (Maintenance)'), 'Recalibrate');
  assert.equal(titleKind('1150 - Door Glass and Regulators'), 'Reference');
});

test('parseTorqueTables: closeout panel includes the 4.5 Nm x11-bolt row', () => {
  const specs = parseTorqueTables(page('GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A').tables);
  assert.ok(specs.length >= 3);
  assert.ok(specs.some((s) => s.torque === '4.5 Nm (3.3 lbs-ft)'));
});

test('resolveSeeRef: exact then prefix match', () => {
  const map = new Map([
    ['Glass - Door - Front - LH (Model Y Premium) (Remove and Replace)', 'GUID-GLASS'],
    ['Window Regulator (Recalibrate) (Maintenance)', 'GUID-RECAL'],
  ]);
  assert.equal(resolveSeeRef('Glass - Door - Front - LH (Model Y Premium)', map), 'GUID-GLASS');
  assert.equal(resolveSeeRef('Window Regulator (Recalibrate) (Maintenance)', map), 'GUID-RECAL');
  assert.equal(resolveSeeRef('Door Trim - Front - LH (Remove and Replace)', map), null);
});
```

- [ ] Run it, expect FAIL (module not found): `node --test tools/lib/` → `Cannot find module './parse.cjs'`.
- [ ] Write the minimal implementation `tools/lib/parse.cjs` (exact content):

```js
'use strict';
// Pure parsers for Tesla Model Y 2025 service-manual page JSONs (crawler capture
// schema — see docs/distilled/tesla-corpus-notes.md). No I/O in this module.

function parseProcedureMeta(textContent) {
  const mobile_capable = /Not Mobile Capable/.test(textContent)
    ? false
    : /Mobile Capable/.test(textContent)
      ? true
      : null;
  const m = textContent.match(/Correction code ([0-9][0-9 ]*?)\s*FRT\s+([0-9]+(?:\.[0-9]+)?)/);
  return {
    mobile_capable,
    correction_code: m ? m[1].trim() : null,
    frt_hours: m ? Number(m[2]) : null,
  };
}

// In the crawler's innerText capture the severity keyword sits alone on a line
// with the callout body on the following line.
function parseCallouts(textContent) {
  const out = [];
  const re = /^(WARNING|CAUTION)\s*\n([^\n]+)/gm;
  let m;
  while ((m = re.exec(textContent)) !== null) {
    out.push({ severity: m[1], text: m[2].trim() });
  }
  return out;
}

// Captures "See <Title> (<First Parenthetical>)". Refs without a parenthetical
// (e.g. "See Flat Rate Times to learn more...") are boilerplate and skipped.
function parseSeeRefs(textContent) {
  const out = [];
  const seen = new Set();
  const re = /\b[Ss]ee ([A-Z][^.\n(]{2,80}\([^)]+\))/g;
  let m;
  while ((m = re.exec(textContent)) !== null) {
    const title = m[1].trim();
    if (!seen.has(title)) { seen.add(title); out.push(title); }
  }
  return out;
}

function slugifyTitle(title) {
  let t = title.trim();
  while (/\s*\([^)]*\)\s*$/.test(t)) t = t.replace(/\s*\([^)]*\)\s*$/, '');
  return t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
}

function titleKind(title) {
  if (title.includes('(Recalibrate)')) return 'Recalibrate';
  if (title.includes('(Remove and Replace)')) return 'R&R';
  if (title.includes('(Remove and Install)')) return 'R&I';
  if (title.includes('(Adjust)')) return 'Adjust';
  if (title.includes('(Maintenance)')) return 'Maintenance';
  return 'Reference';
}

// Only tables whose header row is Description / Torque Value are torque tables.
function parseTorqueTables(tables) {
  const specs = [];
  for (const table of tables || []) {
    if (!table.length || table[0][0] !== 'Description' || table[0][1] !== 'Torque Value') continue;
    for (const row of table.slice(1)) {
      specs.push({
        description: row[0] || '',
        torque: row[1] || '',
        tools: row[2] || '',
        reuse_replace: row[3] || '',
        notes: row[4] || '',
      });
    }
  }
  return specs;
}

// Captured See-refs stop at their first parenthetical, so "Glass - Door - Front -
// LH (Model Y Premium)" must prefix-match the page titled "... (Model Y Premium)
// (Remove and Replace)".
function resolveSeeRef(refTitle, titleToGuid) {
  if (titleToGuid.has(refTitle)) return titleToGuid.get(refTitle);
  for (const [title, guid] of titleToGuid) {
    if (title.startsWith(refTitle + ' (')) return guid;
  }
  return null;
}

module.exports = {
  parseProcedureMeta, parseCallouts, parseSeeRefs,
  slugifyTitle, titleKind, parseTorqueTables, resolveSeeRef,
};
```

- [ ] Run: `node --test tools/lib/` → expect ALL PASS (11 tests). If a real-page assertion fails, the corpus value differs from this plan — inspect the page JSON directly and fix the TEST to the corpus truth (the corpus is ground truth, this plan is not), noting the change for Task 10's hand-verify.
- [ ] Commit: `git add tools/lib && git commit -m "phase1: corpus parsers for FRT/codes/callouts/see-refs/torque (TDD)"`

---

### Task 3: Elastic-authored overlay (components + symptom narrative)

**Files:**
- Create: `data/overlay.json`
- Test: verification command below (schema is enforced by Task 4's `validateGraph` + tests)

**Interfaces:**
- Produces: `data/overlay.json` with shape `{provenance: 'elastic-authored', nodes: object[], edges: object[]}`, consumed by `buildGraph(pages, overlay)` in Task 4. Component ids here are the contract for `data/layers.json` (Task 6).

- [ ] Write `data/overlay.json` (exact content — this is the hand-authored Elastic layer; the manual has no symptom→cause trees):

```json
{
  "provenance": "elastic-authored",
  "nodes": [
    { "id": "lh-front-door", "type": "component", "label": "LH Front Door", "subsystem": "11", "parent": null },
    { "id": "closeout-panel-front-lh", "type": "component", "label": "Window Regulator Closeout Panel - Front Door - LH", "subsystem": "1150", "parent": "lh-front-door" },
    { "id": "window-regulator-mechanism-front-lh", "type": "component", "label": "Window Regulator Mechanism - Front Door - LH", "subsystem": "1150", "parent": "lh-front-door" },
    { "id": "window-regulator-motor-front-lh", "type": "component", "label": "Window Regulator Motor - Front - LH", "subsystem": "1150", "parent": "lh-front-door" },
    { "id": "door-glass-front-lh", "type": "component", "label": "Door Glass - Front - LH", "subsystem": "1150", "parent": "lh-front-door" },
    { "id": "glass-run-seal-front-lh", "type": "component", "label": "Glass Run Seal - Front Door - LH", "subsystem": "1150", "parent": "lh-front-door" },
    { "id": "exterior-door-handle-front-lh", "type": "component", "label": "Exterior Door Handle - Front - LH", "subsystem": "1145", "parent": "lh-front-door" },
    { "id": "door-handle-sensor-front-lh", "type": "component", "label": "Exterior Door Handle Sensor - Front - LH", "subsystem": "1145", "parent": "lh-front-door" },
    { "id": "window-wont-move", "type": "symptom", "label": "Window won't move", "description": "LH front window does not raise or lower from the switch; no obvious glass obstruction." },
    { "id": "window-needs-recalibration", "type": "fault", "label": "Window regulator lost calibration", "description": "Motor and mechanism intact; position calibration lost (e.g. after LV power interruption)." },
    { "id": "regulator-motor-failed", "type": "fault", "label": "Window regulator motor failed", "description": "Motor does not drive the regulator cables; no movement from the switch." },
    { "id": "check-window-switch-response", "type": "check", "label": "Check switch response in Service Mode", "instruction": "In Service Mode, actuate the LH front window switch and observe motor response and any window/regulator DTCs.", "expected": "Calibration fault: motor runs but the window stops short. Motor fault: no motor response at all." }
  ],
  "edges": [
    { "source": "closeout-panel-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "window-regulator-mechanism-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "window-regulator-motor-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "door-glass-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "glass-run-seal-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "exterior-door-handle-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "door-handle-sensor-front-lh", "target": "lh-front-door", "type": "part_of" },
    { "source": "GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A", "target": "closeout-panel-front-lh", "type": "applies_to" },
    { "source": "GUID-800A2FB3-5649-4A79-BF0D-E7EB60207751", "target": "window-regulator-mechanism-front-lh", "type": "applies_to" },
    { "source": "GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3", "target": "window-regulator-motor-front-lh", "type": "applies_to" },
    { "source": "GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE", "target": "window-regulator-motor-front-lh", "type": "applies_to" },
    { "source": "GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591", "target": "window-regulator-motor-front-lh", "type": "applies_to" },
    { "source": "GUID-B1479C25-E921-47DA-B9DA-228C453BE922", "target": "door-glass-front-lh", "type": "applies_to" },
    { "source": "GUID-2DD95E3C-29F3-40C8-8B06-6BDC049197A9", "target": "glass-run-seal-front-lh", "type": "applies_to" },
    { "source": "GUID-16C00965-038B-4F9E-8C19-4687F4B59D05", "target": "exterior-door-handle-front-lh", "type": "applies_to" },
    { "source": "GUID-DCE46D30-A834-4EFF-86AB-5109C021670C", "target": "door-handle-sensor-front-lh", "type": "applies_to" },
    { "source": "window-wont-move", "target": "window-needs-recalibration", "type": "indicates", "rank": 1 },
    { "source": "window-wont-move", "target": "regulator-motor-failed", "type": "indicates", "rank": 2 },
    { "source": "window-needs-recalibration", "target": "window-regulator-mechanism-front-lh", "type": "located_in" },
    { "source": "regulator-motor-failed", "target": "window-regulator-motor-front-lh", "type": "located_in" },
    { "source": "window-needs-recalibration", "target": "check-window-switch-response", "type": "confirmed_by" },
    { "source": "regulator-motor-failed", "target": "check-window-switch-response", "type": "confirmed_by" },
    { "source": "window-needs-recalibration", "target": "GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591", "type": "resolved_by" },
    { "source": "regulator-motor-failed", "target": "GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3", "type": "resolved_by" }
  ]
}
```

- [ ] Verify it parses and counts match: `node -e "const o=JSON.parse(require('fs').readFileSync('data/overlay.json','utf8'));console.log(o.nodes.length,'nodes',o.edges.length,'edges')"` → `12 nodes 26 edges`.
- [ ] Commit: `git add data/overlay.json && git commit -m "phase1: Elastic-authored overlay (components + window-wont-move narrative)"`

---

### Task 4: Graph build script (TDD) → data/graph.json

**Files:**
- Create: `tools/build_graph.cjs`
- Test: `tools/build_graph.test.cjs`

**Interfaces:**
- Consumes: `data/sample/*.html.json`, `data/overlay.json`, and Task 2's parsers.
- Produces (exported from `tools/build_graph.cjs`):
  - `loadPages(sampleDir: string) -> Array<{guid: string, json: object}>` (sorted by filename)
  - `buildGraph(pages, overlay) -> {nodes: object[], edges: object[]}` — procedure node props: `id` (Tesla GUID), `type: 'procedure'`, `label`, `kind`, `frt_hours`, `correction_code`, `mobile_capable`, `torque_specs[]`, `callouts[]`, `source_url`, `provenance: 'tesla-derived'`; edge types `see|delegates_to|followed_by` plus overlay edge types verbatim
  - `validateGraph(graph) -> true` (throws on duplicate ids / dangling endpoints)
- Produces on disk: `data/graph.json` — THE artifact the UI (Task 8) and phase 2's Sigma view both load.

- [ ] Write the failing test file `tools/build_graph.test.cjs` (exact content):

```js
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { loadPages, buildGraph, validateGraph } = require('./build_graph.cjs');

const ROOT = path.join(__dirname, '..');
const pages = loadPages(path.join(ROOT, 'data', 'sample'));
const overlay = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'overlay.json'), 'utf8'));
const graph = buildGraph(pages, overlay);

const CLOSEOUT = 'GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A';
const MOTOR_RR = 'GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3';
const MOTOR_RI = 'GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE';
const RECAL = 'GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591';
const GLASS = 'GUID-B1479C25-E921-47DA-B9DA-228C453BE922';

test('loads exactly the 10 phase-1 pages', () => {
  assert.equal(pages.length, 10);
});

test('graph has 9 procedure nodes + 1 reference node, all with source_url', () => {
  const procs = graph.nodes.filter((n) => n.type === 'procedure');
  assert.equal(procs.length, 9);
  assert.equal(graph.nodes.filter((n) => n.type === 'reference').length, 1);
  for (const p of procs) {
    assert.ok(p.frt_hours > 0, `${p.id} missing frt_hours`);
    assert.match(p.correction_code, /^[0-9 ]+$/, `${p.id} missing correction_code`);
    assert.match(p.source_url,
      /^https:\/\/service\.tesla\.com\/docs\/ModelY\/ServiceManual\/2025\/en-us\/GUID-/);
    assert.equal(p.provenance, 'tesla-derived');
  }
});

test('motor R&R node carries the manual metadata', () => {
  const n = graph.nodes.find((x) => x.id === MOTOR_RR);
  assert.equal(n.kind, 'R&R');
  assert.equal(n.frt_hours, 0.24);
  assert.equal(n.correction_code, '1150010032');
  assert.equal(n.mobile_capable, true);
});

test('R&R -> R&I -> Recalibrate chain is typed', () => {
  assert.ok(graph.edges.some((e) => e.source === MOTOR_RR && e.target === MOTOR_RI && e.type === 'delegates_to'));
  assert.ok(graph.edges.some((e) => e.source === MOTOR_RR && e.target === RECAL && e.type === 'followed_by'));
});

test('prefix resolution: closeout sees door glass (Model Y Premium)', () => {
  assert.ok(graph.edges.some((e) => e.source === CLOSEOUT && e.target === GLASS && e.type === 'see'));
});

test('dangling refs become external nodes (door trim et al.)', () => {
  const trim = graph.nodes.find((n) => n.id === 'door-trim-front-lh');
  assert.equal(trim.type, 'external');
  assert.equal(trim.note, 'outside crawled corpus');
  assert.ok(graph.edges.some((e) => e.source === MOTOR_RI && e.target === 'door-trim-front-lh' && e.type === 'see'));
  for (const slug of ['lv-power', 'gateway', 'door-pressure-sensor']) {
    assert.ok(graph.nodes.some((n) => n.id === slug && n.type === 'external'), `missing external ${slug}`);
  }
});

test('overlay is merged and the whole graph validates', () => {
  assert.ok(graph.nodes.some((n) => n.id === 'window-wont-move' && n.type === 'symptom'));
  assert.ok(graph.edges.some((e) => e.type === 'resolved_by' && e.target === RECAL));
  assert.equal(validateGraph(graph), true);
});

test('build is deterministic', () => {
  assert.deepEqual(buildGraph(pages, overlay), graph);
});
```

- [ ] Run it, expect FAIL: `node --test tools/` → `Cannot find module './build_graph.cjs'` (parse tests still pass).
- [ ] Write `tools/build_graph.cjs` (exact content):

```js
#!/usr/bin/env node
'use strict';
// Build data/graph.json from data/sample/*.html.json + data/overlay.json.
// Deterministic (sorted nodes/edges) so the committed artifact diffs cleanly.
// Contract: DEMO-PLAN section 2 — procedure/reference ids ARE Tesla GUIDs.

const fs = require('node:fs');
const path = require('node:path');
const {
  parseProcedureMeta, parseCallouts, parseSeeRefs,
  slugifyTitle, titleKind, parseTorqueTables, resolveSeeRef,
} = require('./lib/parse.cjs');

const ROOT = path.join(__dirname, '..');

function loadPages(sampleDir) {
  return fs.readdirSync(sampleDir)
    .filter((f) => f.startsWith('docs_') && f.endsWith('.html.json'))
    .sort()
    .map((f) => ({
      guid: f.replace(/^docs_ModelY_ServiceManual_2025_en-us_/, '').replace(/\.html\.json$/, ''),
      json: JSON.parse(fs.readFileSync(path.join(sampleDir, f), 'utf8')),
    }));
}

function buildGraph(pages, overlay) {
  const nodes = [];
  const edges = [];
  const titleToGuid = new Map(pages.map((p) => [p.json.title, p.guid]));
  const guidToTitle = new Map(pages.map((p) => [p.guid, p.json.title]));
  const externals = new Map();

  for (const { guid, json } of pages) {
    if (/^\d{4} - /.test(json.title)) {
      // Section index page: reference node. Skip its See-refs — it inlines every
      // child page's summary, which would produce meaningless index->child edges.
      nodes.push({
        id: guid, type: 'reference', label: json.title, role: 'section index',
        source_url: json.url, provenance: 'tesla-derived',
      });
      continue;
    }
    const meta = parseProcedureMeta(json.textContent);
    nodes.push({
      id: guid,
      type: 'procedure',
      label: json.title,
      kind: titleKind(json.title),
      frt_hours: meta.frt_hours,
      correction_code: meta.correction_code,
      mobile_capable: meta.mobile_capable,
      torque_specs: parseTorqueTables(json.tables),
      callouts: parseCallouts(json.textContent),
      source_url: json.url,
      provenance: 'tesla-derived',
    });
    for (const ref of parseSeeRefs(json.textContent)) {
      const target = resolveSeeRef(ref, titleToGuid);
      if (target) {
        const tgtTitle = guidToTitle.get(target);
        let type = 'see';
        if (titleKind(tgtTitle) === 'Recalibrate') type = 'followed_by';
        else if (titleKind(json.title) === 'R&R' && titleKind(tgtTitle) === 'R&I'
          && slugifyTitle(json.title) === slugifyTitle(tgtTitle)) type = 'delegates_to';
        edges.push({ source: guid, target, type, provenance: 'tesla-derived' });
      } else {
        const slug = slugifyTitle(ref);
        if (!externals.has(slug)) externals.set(slug, ref);
        edges.push({ source: guid, target: slug, type: 'see', provenance: 'tesla-derived' });
      }
    }
  }

  for (const [slug, title] of [...externals.entries()].sort()) {
    nodes.push({ id: slug, type: 'external', label: title, note: 'outside crawled corpus', provenance: 'tesla-derived' });
  }
  for (const n of overlay.nodes) nodes.push({ ...n, provenance: 'elastic-authored' });
  for (const e of overlay.edges) edges.push({ ...e, provenance: 'elastic-authored' });

  nodes.sort((a, b) => a.id.localeCompare(b.id));
  const seen = new Set();
  const uniqueEdges = edges.filter((e) => {
    const key = `${e.source}|${e.target}|${e.type}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
  uniqueEdges.sort((a, b) =>
    `${a.source}|${a.target}|${a.type}`.localeCompare(`${b.source}|${b.target}|${b.type}`));
  return { nodes, edges: uniqueEdges };
}

function validateGraph(graph) {
  const ids = new Set(graph.nodes.map((n) => n.id));
  if (ids.size !== graph.nodes.length) throw new Error('duplicate node ids in graph');
  const missing = [];
  for (const e of graph.edges) {
    if (!ids.has(e.source)) missing.push(`${e.type} edge: missing source "${e.source}"`);
    if (!ids.has(e.target)) missing.push(`${e.type} edge: missing target "${e.target}"`);
  }
  if (missing.length) throw new Error('dangling edge endpoints:\n' + missing.join('\n'));
  return true;
}

function main() {
  const pages = loadPages(path.join(ROOT, 'data', 'sample'));
  const overlay = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'overlay.json'), 'utf8'));
  const graph = buildGraph(pages, overlay);
  validateGraph(graph);
  fs.writeFileSync(path.join(ROOT, 'data', 'graph.json'), JSON.stringify(graph, null, 2) + '\n');
  console.log(`graph.json: ${graph.nodes.length} nodes, ${graph.edges.length} edges`);
}

if (require.main === module) main();
module.exports = { loadPages, buildGraph, validateGraph };
```

- [ ] Run: `node --test tools/` → expect ALL PASS (parse + build tests). If an external-slug assertion fails, print what was actually derived (`node -e "const {loadPages,buildGraph}=require('./tools/build_graph.cjs');const o=require('./data/overlay.json');console.log(buildGraph(loadPages('data/sample'),o).nodes.filter(n=>n.type==='external').map(n=>n.id))"`) and align the TEST with corpus truth.
- [ ] Build the committed artifact: `npm run build` → expect a line like `graph.json: 30 nodes, 42 edges` — 9 procedures + 1 reference + 8 externals + 12 overlay nodes; 16 derived see/delegates_to/followed_by edges + 26 overlay edges (exact numbers depend on derived externals; what matters is the tests pass and validate throws nothing).
- [ ] Re-run build and confirm determinism: `npm run build && git diff --stat data/graph.json` after a second run shows no further change.
- [ ] Commit: `git add tools/build_graph.cjs tools/build_graph.test.cjs data/graph.json && git commit -m "phase1: build_graph.cjs -> committed graph.json (typed See-X chain, externals, overlay merge)"`

---

### Task 5: Door cutaway SVG (Elastic original line art)

**Files:**
- Create: `assets/door-cutaway.svg`
- Test: structural verification command below (art cannot be TDD'd; Task 6's validator locks the group ids)

**Interfaces:**
- Produces: 7 SVG groups with ids `layer-door-trim`, `layer-closeout-panel`, `layer-regulator-mechanism`, `layer-regulator-motor`, `layer-door-glass`, `layer-glass-run-seal`, `layer-exterior-handle` — the `svg_id` contract for `data/layers.json` (Task 6) and the class-toggling contract for `js/app.js` (Task 8). All strokes use `currentColor`; peel states are pure CSS classes (`peeled|active|pending`) added by the app.

- [ ] Write `assets/door-cutaway.svg` (exact content below — original simplified schematic, exploded interior→exterior left→right; the 11 closeout bolts echo the R&R torque table's "Bolts (x11)" row. Do NOT trace any Tesla figure):

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 660" role="img" aria-labelledby="cutaway-title">
  <title id="cutaway-title">LH front door, window regulator access path - Elastic Engineering original schematic</title>
  <defs>
    <marker id="peel-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="currentColor"/>
    </marker>
  </defs>

  <g id="layer-door-trim" class="layer" data-layer="door-trim">
    <title>Door Trim (interior) - outside crawled corpus</title>
    <path d="M60 130 h120 a14 14 0 0 1 14 14 v366 a14 14 0 0 1 -14 14 H60 z" fill="none" stroke="currentColor" stroke-width="2.5" stroke-dasharray="10 7"/>
    <rect x="84" y="300" width="82" height="26" rx="13" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="6 5"/>
    <circle cx="100" cy="190" r="13" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="5 4"/>
    <path d="M84 360 h82 v120 h-82 z" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="6 5"/>
    <text x="127" y="110" text-anchor="middle" class="svg-label">Door Trim</text>
  </g>

  <g id="layer-closeout-panel" class="layer" data-layer="closeout-panel">
    <title>Window Regulator Closeout Panel</title>
    <rect x="250" y="140" width="160" height="380" rx="10" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <ellipse cx="330" cy="250" rx="42" ry="30" fill="none" stroke="currentColor" stroke-width="2"/>
    <ellipse cx="330" cy="420" rx="52" ry="40" fill="none" stroke="currentColor" stroke-width="2"/>
    <circle cx="265" cy="155" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="330" cy="152" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="395" cy="155" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="398" cy="240" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="398" cy="330" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="398" cy="420" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="395" cy="505" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="330" cy="508" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="265" cy="505" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="262" cy="330" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <circle cx="262" cy="240" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/>
    <text x="330" y="110" text-anchor="middle" class="svg-label">Closeout Panel</text>
  </g>

  <g id="layer-regulator-mechanism" class="layer" data-layer="regulator-mechanism">
    <title>Window Regulator Mechanism</title>
    <line x1="480" y1="150" x2="470" y2="510" stroke="currentColor" stroke-width="3"/>
    <line x1="590" y1="150" x2="600" y2="510" stroke="currentColor" stroke-width="3"/>
    <circle cx="480" cy="155" r="8" fill="none" stroke="currentColor" stroke-width="2"/>
    <circle cx="470" cy="505" r="8" fill="none" stroke="currentColor" stroke-width="2"/>
    <circle cx="590" cy="155" r="8" fill="none" stroke="currentColor" stroke-width="2"/>
    <circle cx="600" cy="505" r="8" fill="none" stroke="currentColor" stroke-width="2"/>
    <line x1="480" y1="160" x2="598" y2="500" stroke="currentColor" stroke-width="1.5"/>
    <line x1="588" y1="160" x2="472" y2="500" stroke="currentColor" stroke-width="1.5"/>
    <rect x="465" y="300" width="26" height="40" rx="4" fill="none" stroke="currentColor" stroke-width="2"/>
    <rect x="580" y="300" width="26" height="40" rx="4" fill="none" stroke="currentColor" stroke-width="2"/>
    <text x="535" y="110" text-anchor="middle" class="svg-label">Regulator Mechanism</text>
  </g>

  <g id="layer-regulator-motor" class="layer" data-layer="regulator-motor">
    <title>Window Regulator Motor</title>
    <circle cx="700" cy="330" r="46" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <circle cx="700" cy="330" r="22" fill="none" stroke="currentColor" stroke-width="2"/>
    <circle cx="700" cy="330" r="4" fill="currentColor"/>
    <rect x="662" y="390" width="76" height="34" rx="8" fill="none" stroke="currentColor" stroke-width="2"/>
    <path d="M746 330 h28 v-14 h18" fill="none" stroke="currentColor" stroke-width="2"/>
    <text x="700" y="110" text-anchor="middle" class="svg-label">Regulator Motor</text>
  </g>

  <g id="layer-door-glass" class="layer" data-layer="door-glass">
    <title>Door Glass (Model Y Premium)</title>
    <path d="M830 200 q60 -46 140 -34 l-10 320 -120 18 z" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <line x1="852" y1="220" x2="846" y2="470" stroke="currentColor" stroke-width="1" opacity="0.6"/>
    <line x1="880" y1="205" x2="872" y2="480" stroke="currentColor" stroke-width="1" opacity="0.4"/>
    <text x="905" y="110" text-anchor="middle" class="svg-label">Door Glass</text>
  </g>

  <g id="layer-glass-run-seal" class="layer" data-layer="glass-run-seal">
    <title>Glass Run Seal</title>
    <path d="M1030 500 V240 q0 -70 70 -70 h60" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <path d="M1046 500 V244 q0 -56 56 -56 h58" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <path d="M1030 500 h16 M1160 170 v18" stroke="currentColor" stroke-width="2"/>
    <text x="1100" y="110" text-anchor="middle" class="svg-label">Glass Run Seal</text>
  </g>

  <g id="layer-exterior-handle" class="layer" data-layer="exterior-handle">
    <title>Exterior Handle and Handle Sensor</title>
    <path d="M1210 140 h110 a16 16 0 0 1 16 16 v348 a16 16 0 0 1 -16 16 h-110 z" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <rect x="1240" y="255" width="72" height="20" rx="10" fill="none" stroke="currentColor" stroke-width="2.5"/>
    <circle cx="1276" cy="300" r="6" fill="currentColor"/>
    <line x1="1276" y1="306" x2="1276" y2="330" stroke="currentColor" stroke-width="1.5" stroke-dasharray="3 3"/>
    <text x="1273" y="110" text-anchor="middle" class="svg-label">Handle + Sensor</text>
  </g>

  <line x1="70" y1="590" x2="1330" y2="590" stroke="currentColor" stroke-width="1.5" marker-end="url(#peel-arrow)" opacity="0.5"/>
  <text x="700" y="625" text-anchor="middle" class="svg-note">interior (cabin) to exterior (street) - peel order follows the manual's See-X access path</text>
</svg>
```

- [ ] Structural check (all 7 layer ids present exactly once): `node -e "const s=require('fs').readFileSync('assets/door-cutaway.svg','utf8');const ids=['layer-door-trim','layer-closeout-panel','layer-regulator-mechanism','layer-regulator-motor','layer-door-glass','layer-glass-run-seal','layer-exterior-handle'];for(const id of ids){const c=s.split('id=\"'+id+'\"').length-1;if(c!==1)throw new Error(id+' count '+c)};console.log('7 layer groups OK')"` → `7 layer groups OK`.
- [ ] Visual check: `open assets/door-cutaway.svg` (renders in Safari; strokes may show black since currentColor defaults — fine, the page CSS colors it).
- [ ] Polish pass (optional but recommended): invoke the `frontend-design` skill and refine proportions/line weights WITHOUT changing any `id`/`class`/`data-layer` attribute, then re-run the structural check.
- [ ] Commit: `git add assets/door-cutaway.svg && git commit -m "phase1: original Elastic door cutaway SVG (7 layer groups)"`

---

### Task 6: Curated layers.json + validator (TDD)

**Files:**
- Create: `data/layers.json`, `tools/validate_layers.cjs`
- Test: `tools/validate_layers.test.cjs`

**Interfaces:**
- Consumes: `data/graph.json` (Task 4), `assets/door-cutaway.svg` (Task 5).
- Produces:
  - `data/layers.json` with shape `{view_title: string, caveat: string, layers: Array<{order: number, layer_id: string, label: string, svg_id: string, component_ids: string[], external: boolean, procedure_guids: string[], narration: string}>}` — consumed by `js/peel.js` (Task 7) and `js/app.js` (Task 8)
  - `validateLayers(layersDoc, graph, svgText) -> string[]` (list of problems; empty = valid), exported from `tools/validate_layers.cjs`; CLI exits 1 on problems

- [ ] Write the failing test `tools/validate_layers.test.cjs` (exact content):

```js
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { validateLayers } = require('./validate_layers.cjs');

const ROOT = path.join(__dirname, '..');
const layersDoc = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'layers.json'), 'utf8'));
const graph = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'graph.json'), 'utf8'));
const svgText = fs.readFileSync(path.join(ROOT, 'assets', 'door-cutaway.svg'), 'utf8');

test('the real layers.json validates cleanly with 7 layers', () => {
  assert.deepEqual(validateLayers(layersDoc, graph, svgText), []);
  assert.equal(layersDoc.layers.length, 7);
});

test('layer 4 (regulator motor) carries the full R&R/R&I/Recalibrate trio', () => {
  const motor = layersDoc.layers.find((l) => l.layer_id === 'regulator-motor');
  assert.deepEqual(motor.procedure_guids, [
    'GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3',
    'GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE',
    'GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591',
  ]);
});

test('validator catches a bad GUID', () => {
  const broken = JSON.parse(JSON.stringify(layersDoc));
  broken.layers[1].procedure_guids.push('GUID-DOES-NOT-EXIST');
  const problems = validateLayers(broken, graph, svgText);
  assert.ok(problems.some((p) => p.includes('GUID-DOES-NOT-EXIST')));
});

test('validator catches a missing svg group', () => {
  const broken = JSON.parse(JSON.stringify(layersDoc));
  broken.layers[0].svg_id = 'layer-nonexistent';
  const problems = validateLayers(broken, graph, svgText);
  assert.ok(problems.some((p) => p.includes('layer-nonexistent')));
});
```

- [ ] Run it, expect FAIL: `node --test tools/` → `Cannot find module './validate_layers.cjs'` (and `data/layers.json` missing).
- [ ] Write `data/layers.json` (exact content — this IS the ~30-minute human curation output; narrations quote real FRTs/codes and state the access path honestly):

```json
{
  "view_title": "Window Regulator Access Path — LH Front Door",
  "caveat": "Layer order follows the manual's See-X procedure chain — one real disassembly path through the door, not a total ordering of every door part. Regulator mechanism, motor, and glass share one plane behind the closeout panel.",
  "layers": [
    {
      "order": 1, "layer_id": "door-trim", "label": "Door Trim (interior)",
      "svg_id": "layer-door-trim", "component_ids": ["door-trim-front-lh"], "external": true,
      "procedure_guids": [],
      "narration": "Interior trim panel — outside the crawled corpus. The manual's Window Regulator Motor R&I and Door Glass R&R both begin here: 'See Door Trim - Front - LH (Remove and Replace)'. Every deeper layer is reached through this panel."
    },
    {
      "order": 2, "layer_id": "closeout-panel", "label": "Regulator Closeout Panel",
      "svg_id": "layer-closeout-panel", "component_ids": ["closeout-panel-front-lh"], "external": false,
      "procedure_guids": ["GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A"],
      "narration": "You are at the window regulator closeout panel, the structural panel behind the trim. Access procedure: Closeout Panel R&R — correction code 1150010502, FRT 0.66 h, Not Mobile Capable. The handle, sensor, glass, and motor procedures all route through it."
    },
    {
      "order": 3, "layer_id": "regulator-mechanism", "label": "Window Regulator Mechanism",
      "svg_id": "layer-regulator-mechanism", "component_ids": ["window-regulator-mechanism-front-lh"], "external": false,
      "procedure_guids": ["GUID-800A2FB3-5649-4A79-BF0D-E7EB60207751"],
      "narration": "Window regulator mechanism: rails, cables, and guide blocks. Reached via Closeout Panel R&R; its own R&R is correction code 1150010702, FRT 0.72 h, Mobile Capable."
    },
    {
      "order": 4, "layer_id": "regulator-motor", "label": "Window Regulator Motor",
      "svg_id": "layer-regulator-motor", "component_ids": ["window-regulator-motor-front-lh"], "external": false,
      "procedure_guids": ["GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3", "GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE", "GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591"],
      "narration": "Window regulator motor. Its R&R (1150010032, FRT 0.24 h) delegates to the R&I worker procedure (1150010031, FRT 0.18 h) and is followed by Window Regulator Recalibrate (11500010, FRT 0.05 h) — the manual's R&R → R&I → Recalibrate chain."
    },
    {
      "order": 5, "layer_id": "door-glass", "label": "Door Glass",
      "svg_id": "layer-door-glass", "component_ids": ["door-glass-front-lh"], "external": false,
      "procedure_guids": ["GUID-B1479C25-E921-47DA-B9DA-228C453BE922"],
      "narration": "Door glass (Model Y Premium). R&R is correction code 1020010102, FRT 0.30 h, Mobile Capable. The glass shares the plane behind the closeout panel with the regulator — order here follows the access path, not strict depth."
    },
    {
      "order": 6, "layer_id": "glass-run-seal", "label": "Glass Run Seal",
      "svg_id": "layer-glass-run-seal", "component_ids": ["glass-run-seal-front-lh"], "external": false,
      "procedure_guids": ["GUID-2DD95E3C-29F3-40C8-8B06-6BDC049197A9"],
      "narration": "Glass run seal — the channel that guides the glass in the door frame. R&R is correction code 1150010102, FRT 0.24 h, Mobile Capable."
    },
    {
      "order": 7, "layer_id": "exterior-handle", "label": "Exterior Handle + Sensor",
      "svg_id": "layer-exterior-handle", "component_ids": ["exterior-door-handle-front-lh", "door-handle-sensor-front-lh"], "external": false,
      "procedure_guids": ["GUID-16C00965-038B-4F9E-8C19-4687F4B59D05", "GUID-DCE46D30-A834-4EFF-86AB-5109C021670C"],
      "narration": "Outer skin: exterior door handle (R&I 1145010212, FRT 0.66 h) and its impact-pressure sensor (R&R 1145010032, FRT 0.60 h). Both procedures route inward through the closeout panel — outermost physically, reached from inside."
    }
  ]
}
```

- [ ] Write `tools/validate_layers.cjs` (exact content):

```js
#!/usr/bin/env node
'use strict';
// Validate data/layers.json against data/graph.json and assets/door-cutaway.svg.
// Every curated claim must resolve: GUIDs to graph procedure nodes, component ids
// to component/external nodes, svg_ids to groups in the cutaway.

const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');

function validateLayers(layersDoc, graph, svgText) {
  const problems = [];
  const layers = layersDoc.layers || [];
  const orders = layers.map((l) => l.order).slice().sort((a, b) => a - b);
  const expected = layers.map((_, i) => i + 1);
  if (JSON.stringify(orders) !== JSON.stringify(expected)) {
    problems.push(`layer orders must be contiguous 1..${layers.length}, got: ${orders.join(', ')}`);
  }
  const nodeById = new Map(graph.nodes.map((n) => [n.id, n]));
  const seenIds = new Set();
  for (const layer of layers) {
    if (seenIds.has(layer.layer_id)) problems.push(`duplicate layer_id ${layer.layer_id}`);
    seenIds.add(layer.layer_id);
    if (!svgText.includes(`id="${layer.svg_id}"`)) {
      problems.push(`${layer.layer_id}: svg_id "${layer.svg_id}" not found in door-cutaway.svg`);
    }
    for (const cid of layer.component_ids) {
      const n = nodeById.get(cid);
      if (!n) problems.push(`${layer.layer_id}: component_id "${cid}" not in graph.json`);
      else if (n.type !== 'component' && n.type !== 'external') {
        problems.push(`${layer.layer_id}: "${cid}" is type ${n.type}, expected component/external`);
      }
    }
    for (const guid of layer.procedure_guids) {
      const n = nodeById.get(guid);
      if (!n) problems.push(`${layer.layer_id}: procedure_guid "${guid}" not in graph.json`);
      else if (n.type !== 'procedure') {
        problems.push(`${layer.layer_id}: "${guid}" is type ${n.type}, expected procedure`);
      }
    }
    if (layer.external && layer.procedure_guids.length) {
      problems.push(`${layer.layer_id}: external layer must have no procedure_guids`);
    }
    if (!layer.external && !layer.procedure_guids.length) {
      problems.push(`${layer.layer_id}: grounded layer needs at least one procedure_guid`);
    }
  }
  return problems;
}

function main() {
  const layersDoc = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'layers.json'), 'utf8'));
  const graph = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'graph.json'), 'utf8'));
  const svgText = fs.readFileSync(path.join(ROOT, 'assets', 'door-cutaway.svg'), 'utf8');
  const problems = validateLayers(layersDoc, graph, svgText);
  if (problems.length) {
    console.error('layers.json INVALID:\n' + problems.join('\n'));
    process.exit(1);
  }
  console.log(`layers.json OK: ${layersDoc.layers.length} layers, all GUIDs and svg_ids resolve`);
}

if (require.main === module) main();
module.exports = { validateLayers };
```

- [ ] Run: `node --test tools/` → expect ALL PASS, and `npm run validate` → `layers.json OK: 7 layers, all GUIDs and svg_ids resolve`.
- [ ] Note: the `door-trim-front-lh` component_id resolves because Task 4 derived it as an `external` node from the See-refs — if this fails, check `slugifyTitle` output against the graph.
- [ ] Commit: `git add data/layers.json tools/validate_layers.cjs tools/validate_layers.test.cjs && git commit -m "phase1: curated layer stack + validator (7 layers, GUID- and svg-checked)"`

---

### Task 7: Peel logic module (TDD)

**Files:**
- Create: `js/peel.js`
- Test: `js/peel.test.js`

**Interfaces:**
- Consumes: `graph.json` / `layers.json` shapes (Tasks 4/6) as plain objects.
- Produces (ES module exports, consumed by `js/app.js` in Task 8):
  - `layerStateForStep(layers: Array<{layer_id, order}>, step: number) -> Record<string, 'peeled'|'active'|'pending'>`
  - `proceduresForLayer(graph, layersDoc, layerId: string) -> object[]` (procedure nodes in the layer's declared order)
  - `chainForProcedure(graph, guid: string) -> Array<{type: 'delegates_to'|'followed_by', target: string}>`
  - `narrationForStep(layersDoc, step: number) -> string` (`"Step K of N — Label. Narration"`, empty string for out-of-range)

- [ ] Write the failing test `js/peel.test.js` (exact content — ESM because package.json has `"type": "module"`):

```js
import test from 'node:test';
import assert from 'node:assert/strict';
import { layerStateForStep, proceduresForLayer, chainForProcedure, narrationForStep } from './peel.js';

const layersDoc = {
  layers: [
    { order: 1, layer_id: 'a', label: 'A', narration: 'na', procedure_guids: [] },
    { order: 2, layer_id: 'b', label: 'B', narration: 'nb', procedure_guids: ['GUID-1'] },
    { order: 3, layer_id: 'c', label: 'C', narration: 'nc', procedure_guids: ['GUID-2', 'GUID-3'] },
  ],
};
const graph = {
  nodes: [
    { id: 'GUID-1', type: 'procedure' },
    { id: 'GUID-2', type: 'procedure' },
    { id: 'GUID-3', type: 'procedure' },
  ],
  edges: [
    { source: 'GUID-2', target: 'GUID-3', type: 'delegates_to' },
    { source: 'GUID-2', target: 'GUID-1', type: 'followed_by' },
    { source: 'GUID-2', target: 'GUID-1', type: 'see' },
  ],
};

test('layerStateForStep marks peeled/active/pending', () => {
  assert.deepEqual(layerStateForStep(layersDoc.layers, 2), { a: 'peeled', b: 'active', c: 'pending' });
  assert.deepEqual(layerStateForStep(layersDoc.layers, 1), { a: 'active', b: 'pending', c: 'pending' });
});

test('proceduresForLayer resolves guids in declared order', () => {
  assert.deepEqual(proceduresForLayer(graph, layersDoc, 'c').map((n) => n.id), ['GUID-2', 'GUID-3']);
  assert.deepEqual(proceduresForLayer(graph, layersDoc, 'nope'), []);
});

test('chainForProcedure returns only typed chain edges', () => {
  assert.deepEqual(chainForProcedure(graph, 'GUID-2'), [
    { type: 'delegates_to', target: 'GUID-3' },
    { type: 'followed_by', target: 'GUID-1' },
  ]);
  assert.deepEqual(chainForProcedure(graph, 'GUID-1'), []);
});

test('narrationForStep composes the step counter', () => {
  assert.equal(narrationForStep(layersDoc, 1), 'Step 1 of 3 — A. na');
  assert.equal(narrationForStep(layersDoc, 9), '');
});
```

- [ ] Run it, expect FAIL: `node --test js/` → `Cannot find module ... peel.js`.
- [ ] Write `js/peel.js` (exact content):

```js
// Pure peel/lookup logic shared by the browser UI and node:test. No DOM here.

export function layerStateForStep(layers, step) {
  const states = {};
  for (const layer of layers) {
    states[layer.layer_id] =
      layer.order < step ? 'peeled' : layer.order === step ? 'active' : 'pending';
  }
  return states;
}

export function proceduresForLayer(graph, layersDoc, layerId) {
  const layer = layersDoc.layers.find((l) => l.layer_id === layerId);
  if (!layer) return [];
  const byId = new Map(graph.nodes.map((n) => [n.id, n]));
  return layer.procedure_guids.map((g) => byId.get(g)).filter(Boolean);
}

export function chainForProcedure(graph, guid) {
  return graph.edges
    .filter((e) => e.source === guid && (e.type === 'delegates_to' || e.type === 'followed_by'))
    .map((e) => ({ type: e.type, target: e.target }));
}

export function narrationForStep(layersDoc, step) {
  const layer = layersDoc.layers.find((l) => l.order === step);
  if (!layer) return '';
  return `Step ${step} of ${layersDoc.layers.length} — ${layer.label}. ${layer.narration}`;
}
```

- [ ] Run: `node --test js/` → expect ALL PASS (4 tests), then full suite `npm test` → all green.
- [ ] Commit: `git add js/peel.js js/peel.test.js && git commit -m "phase1: peel state machine + layer/procedure lookups (TDD)"`

---

### Task 8: The page — index.html, css/style.css, js/app.js

**Files:**
- Create: `index.html`, `css/style.css`, `js/app.js`
- Test: DOM glue is not unit-tested; verification is the serve + curl smoke below plus Task 10's checklist. All testable logic already lives in `js/peel.js` (Task 7).

**Interfaces:**
- Consumes: `fetch('data/graph.json')`, `fetch('data/layers.json')`, `fetch('assets/door-cutaway.svg')`; imports all four functions from `./peel.js`.
- Produces: DOM ids the 3D task (11) and CSS rely on: `#view-title`, `#view-caveat`, `#locator`, `#locator-door`, `#cutaway-wrap`, `#cutaway`, `#rail`, `#side-panel`, `#narration-text`, `#prev`, `#next`, `#scenario-chip`, `#scenario-detail`.

- [ ] Write `index.html` (exact content):

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Window Regulator Access Path — LH Front Door | Elastic Engineering</title>
<link rel="stylesheet" href="css/style.css">
<script type="importmap">
{ "imports": { "three": "./vendor/three/three.module.js", "three/addons/": "./vendor/three/addons/" } }
</script>
</head>
<body>
<header>
  <p class="brand">Elastic Engineering — Graphical Troubleshooting KB demo</p>
  <h1 id="view-title">Window Regulator Access Path — LH Front Door</h1>
  <p id="view-caveat" class="caveat"></p>
</header>

<section id="context" aria-label="Vehicle context">
  <div id="locator">
    <svg viewBox="0 0 560 190" role="img" aria-label="Car silhouette locator, LH front door highlighted">
      <path d="M30 140 h34 q26 -48 100 -56 l58 -38 q86 -16 160 0 l50 38 q64 8 86 44 l12 12 v22 h-44 a32 32 0 0 0 -64 0 H218 a32 32 0 0 0 -64 0 H30 z" fill="none" stroke="currentColor" stroke-width="3"/>
      <circle cx="186" cy="142" r="24" fill="none" stroke="currentColor" stroke-width="3"/>
      <circle cx="424" cy="142" r="24" fill="none" stroke="currentColor" stroke-width="3"/>
      <path id="locator-door" d="M226 50 l-10 84 h100 l-4 -86 q-48 -8 -86 2 z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="2.5"/>
    </svg>
    <p class="caption">Elastic-drawn silhouette. Click the highlighted LH front door to inspect its layers.</p>
  </div>
</section>

<main>
  <section id="cutaway-wrap">
    <div id="scenario-bar">
      <button id="scenario-chip" type="button">Scenario: window won't move</button>
      <div id="scenario-detail" hidden></div>
    </div>
    <div id="cutaway" aria-label="LH front door layer cutaway"></div>
    <div id="peel-controls">
      <button id="prev" type="button" aria-label="Previous layer">&larr; Prev</button>
      <p id="narration"><span class="badge elastic">Elastic-authored</span> <span id="narration-text"></span></p>
      <button id="next" type="button" aria-label="Next layer">Next &rarr;</button>
    </div>
  </section>
  <aside id="rail-panel">
    <h2>Layers <span class="hint">(&larr;/&rarr; keys step)</span></h2>
    <ol id="rail"></ol>
    <section id="side-panel" aria-live="polite">
      <p class="placeholder">Select a layer to see its real procedures.</p>
    </section>
  </aside>
</main>

<footer>
  <dl class="prov-legend">
    <div><dt><span class="badge tesla">Tesla-derived</span></dt><dd>Factual metadata (FRT, correction codes, torque, warnings) extracted from the openly published Tesla Model Y 2025 Service Manual. No Tesla images or text bodies are republished — every procedure deep-links to the live manual page.</dd></div>
    <div><dt><span class="badge elastic">Elastic-authored</span></dt><dd>Schematic geometry, layer curation, narration, and the symptom/fault/check overlay are original Elastic Engineering work.</dd></div>
  </dl>
  <p>Elastic Engineering, LLC demo. Not affiliated with or endorsed by Tesla, Inc.</p>
</footer>

<script type="module" src="js/app.js"></script>
<script type="module">
  if (new URLSearchParams(location.search).get('context') === '3d') {
    import('./js/context3d.js').catch((e) => console.warn('3D context unavailable:', e.message));
  }
</script>
</body>
</html>
```

- [ ] Write `css/style.css` (exact content):

```css
:root {
  --bg: #f7f6f2;
  --ink: #1f2a33;
  --muted: #5b6b77;
  --accent: #c8551b;
  --accent-soft: #f6e3d7;
  --panel: #ffffff;
  --line: #d8d4cb;
  --tesla-badge: #334b5e;
  --elastic-badge: #c8551b;
  --community-badge: #3b7a57;
  --warning: #a4262c;
  --caution: #8a6d00;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 16px/1.55 "Avenir Next", "Helvetica Neue", Arial, sans-serif;
}
header, footer { padding: 20px 32px; }
.brand { margin: 0; font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); }
h1 { margin: 4px 0 6px; font-size: 28px; }
.caveat { margin: 0; max-width: 70ch; color: var(--muted); font-size: 14px; }
#context { padding: 8px 32px 0; }
#locator { max-width: 420px; color: var(--ink); }
#locator svg { width: 100%; height: auto; }
#locator-door { cursor: pointer; }
#locator-door:hover { fill-opacity: 0.35; }
.caption { font-size: 12.5px; color: var(--muted); margin: 2px 0 0; }
main { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 24px; padding: 12px 32px 32px; align-items: start; }
@media (max-width: 980px) { main { grid-template-columns: 1fr; } }
#cutaway-wrap { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 16px; }
#cutaway svg { width: 100%; height: auto; color: var(--ink); display: block; }
#cutaway .layer { cursor: pointer; transition: opacity 0.35s ease, color 0.35s ease; }
#cutaway .layer.peeled { opacity: 0.16; }
#cutaway .layer.pending { opacity: 0.55; }
#cutaway .layer.active { opacity: 1; color: var(--accent); }
#cutaway .svg-label { font: 600 20px/1 "Avenir Next", Arial, sans-serif; fill: currentColor; }
#cutaway .layer.active .svg-label { font-weight: 700; }
#cutaway .svg-note { font: 13px/1 Arial, sans-serif; fill: var(--muted); }
#peel-controls { display: flex; align-items: center; gap: 14px; margin-top: 10px; }
#peel-controls button {
  border: 1px solid var(--line); background: var(--panel); border-radius: 8px;
  padding: 8px 14px; font: inherit; cursor: pointer;
}
#peel-controls button:hover { background: var(--accent-soft); }
#narration { flex: 1; margin: 0; font-size: 14.5px; }
#scenario-bar { margin-bottom: 10px; }
#scenario-chip {
  border: 1px solid var(--accent); color: var(--accent); background: var(--accent-soft);
  border-radius: 999px; padding: 6px 14px; font: 600 13.5px/1 inherit; cursor: pointer;
}
#scenario-detail { border-left: 3px solid var(--accent); margin: 10px 0 0; padding: 6px 14px; font-size: 14px; }
#rail-panel h2 { margin: 4px 0 8px; font-size: 17px; }
.hint { font-weight: 400; font-size: 12.5px; color: var(--muted); }
#rail { list-style: none; margin: 0 0 16px; padding: 0; }
#rail li {
  display: flex; align-items: baseline; gap: 8px; padding: 8px 10px; border-radius: 8px;
  cursor: pointer; border: 1px solid transparent;
}
#rail li:hover { background: var(--accent-soft); }
#rail li.active { border-color: var(--accent); background: var(--accent-soft); }
#rail li.scenario-hit { box-shadow: inset 3px 0 0 var(--accent); }
#rail .order {
  flex: none; width: 22px; height: 22px; border-radius: 50%; border: 1.5px solid var(--ink);
  display: inline-flex; align-items: center; justify-content: center; font-size: 12.5px;
}
#rail .count, #rail .ext { margin-left: auto; font-size: 12px; color: var(--muted); }
#rail .ext { font-style: italic; }
#side-panel { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; font-size: 14.5px; }
#side-panel h3 { margin: 0 0 6px; }
.placeholder, .ext-note { color: var(--muted); }
.procedure { border-top: 1px solid var(--line); padding-top: 10px; margin-top: 10px; }
.procedure h4 { margin: 0 0 6px; font-size: 15px; }
.badges { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 0 0 6px; }
.badge {
  display: inline-block; padding: 2px 8px; border-radius: 999px;
  font-size: 11px; font-weight: 600; letter-spacing: 0.04em; color: #fff;
}
.badge.tesla { background: var(--tesla-badge); }
.badge.elastic { background: var(--elastic-badge); }
.badge.community { background: var(--community-badge); }
.kind, .frt, .cc { font-size: 12.5px; border: 1px solid var(--line); border-radius: 6px; padding: 2px 6px; }
.mobile.yes { color: #2e6b30; font-size: 12.5px; font-weight: 600; }
.mobile.no { color: var(--warning); font-size: 12.5px; font-weight: 600; }
.chain { font-size: 13px; color: var(--muted); }
.chain-step { display: inline-block; margin-right: 8px; }
.callout { border-left: 4px solid; padding: 6px 10px; border-radius: 4px; font-size: 13.5px; }
.callout.warning { border-color: var(--warning); background: #f9ecec; }
.callout.caution { border-color: var(--caution); background: #f8f3e2; }
table.torque { border-collapse: collapse; width: 100%; font-size: 12.5px; margin: 6px 0; }
table.torque th, table.torque td { border: 1px solid var(--line); padding: 4px 6px; text-align: left; }
table.torque th { background: var(--bg); }
.prov-legend { margin: 0 0 8px; font-size: 13px; }
.prov-legend div { display: flex; gap: 10px; margin-bottom: 6px; align-items: baseline; }
.prov-legend dt { flex: none; }
.prov-legend dd { margin: 0; color: var(--muted); max-width: 90ch; }
footer { border-top: 1px solid var(--line); color: var(--muted); font-size: 13px; }
#context3d canvas { width: 100%; border-radius: 12px; background: #e9e6df; display: block; }
#door-hotspot {
  margin-top: 8px; border: 1px solid var(--accent); color: var(--accent);
  background: var(--accent-soft); border-radius: 8px; padding: 8px 14px; font: inherit; cursor: pointer;
}
a { color: var(--accent); }
```

- [ ] Write `js/app.js` (exact content):

```js
import { layerStateForStep, proceduresForLayer, chainForProcedure, narrationForStep } from './peel.js';

const state = { step: 1, graph: null, layersDoc: null, scenarioOn: false };
const $ = (sel) => document.querySelector(sel);

async function boot() {
  const [graph, layersDoc, svgText] = await Promise.all([
    fetch('data/graph.json').then((r) => r.json()),
    fetch('data/layers.json').then((r) => r.json()),
    fetch('assets/door-cutaway.svg').then((r) => r.text()),
  ]);
  state.graph = graph;
  state.layersDoc = layersDoc;
  $('#view-title').textContent = layersDoc.view_title;
  $('#view-caveat').textContent = layersDoc.caveat;
  $('#cutaway').innerHTML = svgText;
  renderRail();
  renderScenario();
  wireControls();
  goToStep(1);
}

const layers = () => state.layersDoc.layers;
const nodeById = (id) => state.graph.nodes.find((n) => n.id === id);

function renderRail() {
  const rail = $('#rail');
  rail.innerHTML = '';
  for (const layer of layers()) {
    const li = document.createElement('li');
    li.dataset.layer = layer.layer_id;
    const count = layer.procedure_guids.length;
    li.innerHTML = `<span class="order">${layer.order}</span> <span class="label">${layer.label}</span>` +
      (layer.external
        ? ' <span class="ext">outside corpus</span>'
        : ` <span class="count">${count} procedure${count === 1 ? '' : 's'}</span>`);
    li.addEventListener('click', () => goToStep(layer.order));
    rail.appendChild(li);
  }
}

function goToStep(step) {
  state.step = Math.min(Math.max(step, 1), layers().length);
  const states = layerStateForStep(layers(), state.step);
  for (const layer of layers()) {
    const g = document.getElementById(layer.svg_id);
    if (g) {
      g.classList.remove('peeled', 'active', 'pending');
      g.classList.add(states[layer.layer_id]);
    }
    const li = document.querySelector(`#rail li[data-layer="${layer.layer_id}"]`);
    if (li) li.classList.toggle('active', states[layer.layer_id] === 'active');
  }
  $('#narration-text').textContent = narrationForStep(state.layersDoc, state.step);
  renderSidePanel(layers().find((l) => l.order === state.step));
}

function renderSidePanel(layer) {
  const panel = $('#side-panel');
  if (!layer) {
    panel.innerHTML = '<p class="placeholder">Select a layer to see its real procedures.</p>';
    return;
  }
  if (layer.external) {
    const referrers = state.graph.edges
      .filter((e) => layer.component_ids.includes(e.target) && e.type === 'see')
      .map((e) => nodeById(e.source))
      .filter(Boolean);
    panel.innerHTML = `<h3>${layer.label}</h3>
      <p class="ext-note">Outside crawled corpus — modeled as an external node.</p>
      <p><span class="badge tesla">Tesla-derived</span> Referenced by:</p>
      <ul>${referrers.map((n) => `<li>${n.label}</li>`).join('')}</ul>`;
    return;
  }
  const procs = proceduresForLayer(state.graph, state.layersDoc, layer.layer_id);
  panel.innerHTML = `<h3>${layer.label}</h3>` + procs.map(renderProcedure).join('');
}

function renderProcedure(p) {
  const chain = chainForProcedure(state.graph, p.id)
    .map((c) => {
      const t = nodeById(c.target);
      const verb = c.type === 'delegates_to' ? 'delegates to' : 'followed by';
      const frt = t && t.frt_hours != null ? ` (FRT ${t.frt_hours} h)` : '';
      return `<span class="chain-step">${verb} &rarr; ${t ? t.label : c.target}${frt}</span>`;
    })
    .join(' ');
  const torque = p.torque_specs.length
    ? '<table class="torque"><thead><tr><th>Fastener</th><th>Torque</th><th>Tool</th><th>Reuse</th></tr></thead><tbody>' +
      p.torque_specs.map((s) =>
        `<tr><td>${s.description}</td><td>${s.torque}</td><td>${s.tools}</td><td>${s.reuse_replace}</td></tr>`).join('') +
      '</tbody></table>'
    : '';
  const callouts = p.callouts
    .map((c) => `<p class="callout ${c.severity.toLowerCase()}"><strong>${c.severity}</strong> ${c.text}</p>`)
    .join('');
  const mobile = p.mobile_capable === true
    ? '<span class="mobile yes">Mobile Capable</span>'
    : p.mobile_capable === false
      ? '<span class="mobile no">Not Mobile Capable</span>'
      : '';
  return `<article class="procedure">
    <h4>${p.label}</h4>
    <p class="badges"><span class="badge tesla">Tesla-derived</span>
      <span class="kind">${p.kind}</span>${mobile}
      <span class="frt">FRT ${p.frt_hours} h</span>
      <span class="cc">Code ${p.correction_code}</span></p>
    ${chain ? `<p class="chain">${chain}</p>` : ''}
    ${callouts}
    ${torque}
    <p><a href="${p.source_url}" target="_blank" rel="noopener noreferrer">View in Tesla Service Manual &nearr;</a></p>
  </article>`;
}

function renderScenario() {
  const symptom = nodeById('window-wont-move');
  if (!symptom) { $('#scenario-bar').hidden = true; return; }
  const detail = $('#scenario-detail');
  const faults = state.graph.edges
    .filter((e) => e.source === symptom.id && e.type === 'indicates')
    .sort((a, b) => (a.rank || 0) - (b.rank || 0))
    .map((e) => nodeById(e.target))
    .filter(Boolean);
  detail.innerHTML =
    `<p><span class="badge elastic">Elastic-authored</span> <strong>${symptom.label}.</strong> ${symptom.description}</p><ol>` +
    faults.map((f) => {
      const check = state.graph.edges.filter((e) => e.source === f.id && e.type === 'confirmed_by').map((e) => nodeById(e.target))[0];
      const fix = state.graph.edges.filter((e) => e.source === f.id && e.type === 'resolved_by').map((e) => nodeById(e.target))[0];
      return `<li><strong>${f.label}</strong> — confirm: ${check ? check.label : '?'}; fix: ${fix ? `${fix.label} (FRT ${fix.frt_hours} h)` : '?'}</li>`;
    }).join('') + '</ol>';
  $('#scenario-chip').addEventListener('click', () => {
    state.scenarioOn = !state.scenarioOn;
    detail.hidden = !state.scenarioOn;
    const fixGuids = new Set(state.graph.edges.filter((e) => e.type === 'resolved_by').map((e) => e.target));
    for (const layer of layers()) {
      const hit = layer.procedure_guids.some((g) => fixGuids.has(g));
      const li = document.querySelector(`#rail li[data-layer="${layer.layer_id}"]`);
      if (li) li.classList.toggle('scenario-hit', state.scenarioOn && hit);
    }
  });
}

function wireControls() {
  $('#prev').addEventListener('click', () => goToStep(state.step - 1));
  $('#next').addEventListener('click', () => goToStep(state.step + 1));
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'ArrowRight') goToStep(state.step + 1);
    if (ev.key === 'ArrowLeft') goToStep(state.step - 1);
  });
  $('#cutaway').addEventListener('click', (ev) => {
    const g = ev.target.closest('g.layer');
    if (!g) return;
    const layer = layers().find((l) => l.svg_id === g.id);
    if (layer) goToStep(layer.order);
  });
  const door = document.getElementById('locator-door');
  if (door) door.addEventListener('click', () => $('#cutaway-wrap').scrollIntoView({ behavior: 'smooth' }));
}

boot();
```

- [ ] Smoke test (serve + assets reachable):

```bash
cd /Users/user/Developer/graphical-troubleshooter
python3 -m http.server 8080 & SERVER=$!
sleep 1
for p in index.html css/style.css js/app.js js/peel.js data/graph.json data/layers.json assets/door-cutaway.svg; do
  printf '%s ' "$p"; curl -s -o /dev/null -w '%{http_code}\n' "http://localhost:8080/$p"
done
kill $SERVER
```

  → every line ends `200`.
- [ ] Browser check: `open http://localhost:8080` (re-start the server first if killed). Expect: title + caveat, car locator, cutaway with layer 1 active, rail of 7, narration line, side panel; Next/arrow keys step; clicking the motor layer shows 3 procedures with the chain breadcrumb. Fix any console error before proceeding.
- [ ] Commit: `git add index.html css/style.css js/app.js && git commit -m "phase1: peelable cutaway page (rail, narration, side panel, scenario chip)"`

---

### Task 9: Provenance surfacing audit

**Files:**
- Modify: none expected — this is a verification gate over Tasks 3–8 output; fix inline if a check fails.
- Test: commands below.

**Interfaces:** consumes the built site as-is.

- [ ] Every side-panel data block carries the Tesla-derived badge: `grep -c 'badge tesla' js/app.js` → `2` (procedure card template + external-layer panel template); `grep -c 'badge tesla' index.html` → `1` (footer legend). If either count is lower, add the badge where missing.
- [ ] Elastic-authored badge present on narration and scenario: `grep -c 'badge elastic' js/app.js index.html` → app.js `1`, index.html `2` (narration line + footer legend).
- [ ] No Tesla bytes anywhere: `grep -rn 'online-en-US' --include='*.html' --include='*.css' --include='*.js' --include='*.svg' . | grep -v data/sample | grep -v node_modules` → no output (image URLs exist only inside the untouched corpus copies in `data/sample/`).
- [ ] No hotlinks: `grep -rn 'service.tesla.com' index.html css js assets` → no output (the only service.tesla.com strings reaching the browser come from `data/graph.json` `source_url` fields, rendered as user-click deep links).
- [ ] The page never fetches Tesla: served page's network activity is exactly local files (verify in the browser dev-tools Network tab: 7 local requests, zero external).
- [ ] Honesty check: `grep -c 'Access Path' index.html data/layers.json` → ≥1 in each; `grep -ci 'not a total ordering' data/layers.json` → `1`.
- [ ] Commit only if fixes were needed: `git add -A && git commit -m "phase1: provenance surfacing fixes"`

---

### Task 10: Hand-verification pass + local acceptance run

**Files:**
- Modify: none (verification only; fix data inline if a mismatch is found, then re-run `npm run build && npm test`).
- Test: the checklist below IS the test — it implements the spec's acceptance criteria 5, 6, 12.

**Interfaces:** consumes `data/graph.json`, the served page, and the source JSONs in `data/sample/`.

- [ ] Print the graph's procedure metadata for comparison:

```bash
node -e "const g=require('./data/graph.json');for(const n of g.nodes.filter(n=>n.type==='procedure'))console.log(n.id.slice(5,13),'|',n.kind,'|',n.correction_code,'| FRT',n.frt_hours,'| mobile',n.mobile_capable,'|',n.torque_specs.length,'torque |',n.callouts.length,'callouts |',n.label)"
```

- [ ] Check every row against this expected table (extracted 2026-08-21; on mismatch, open the page JSON in `data/sample/` — the corpus is ground truth — fix parser or expectations, rebuild, re-run tests):

| GUID prefix | Kind | Code | FRT | Mobile | Torque rows | Callouts |
|---|---|---|---|---|---|---|
| 3CE068E7 | R&R | 1150010502 | 0.66 | false | ≥3 (incl. 4.5 Nm x11 bolts) | 0 |
| 800A2FB3 | R&R | 1150010702 | 0.72 | true | 0 | 0 |
| B678C0FE | R&R | 1150010032 | 0.24 | true | 0 | 0 |
| 85E135ED | R&I | 1150010031 | 0.18 | false | 0 | 0 |
| BE32E0AF | Recalibrate | 11500010 | 0.05 | true | 0 | 1 CAUTION |
| B1479C25 | R&R | 1020010102 | 0.30 | true | ≥1 (12 Nm) | 1 WARNING + 2 CAUTION |
| 2DD95E3C | R&R | 1150010102 | 0.24 | true | 0 | 0 |
| 16C00965 | R&I | 1145010212 | 0.66 | true | ≥1 (7 Nm, Replace) | 1 WARNING |
| DCE46D30 | R&R | 1145010032 | 0.60 | true | ≥1 (2.5 Nm) | 0 |

- [ ] Spot-check two `source_url` deep links in a human browser (closeout panel and Recalibrate): each opens the matching live service.tesla.com page whose on-page code/FRT equals the side panel's.
- [ ] Full-suite gate: `npm test && npm run build && npm run validate && git status --porcelain` → all tests pass, build changes nothing, validator OK, tree clean.
- [ ] Browser acceptance walk (server on 8080):
  - Step through all 7 layers with Next; narration names each layer and its access procedure with FRT (spec criterion 5).
  - ArrowLeft/ArrowRight and rail clicks and SVG clicks all change the step.
  - Layer 1 (Door Trim) renders dashed, side panel says "Outside crawled corpus" and lists Motor R&I + Door Glass R&R as referrers.
  - Layer 4 (Motor) side panel shows 3 procedures; Motor R&R card shows "delegates to → … (Remove and Install) (FRT 0.18 h)" and "followed by → Window Regulator (Recalibrate) … (FRT 0.05 h)" (spec criterion 3/6).
  - Scenario chip toggles the fault→check→procedure list and highlights layers 3 and 4 in the rail.
- [ ] Mark this checklist complete by committing the checked-off plan file: `git add docs/superpowers/plans/2026-08-21-phase1-layered-inspection.md && git commit -m "phase1: hand-verification pass complete"`

---

### Task 11: 3D context (flag-gated garnish — HUMAN-IN-LOOP, cannot stall phase 1)

**Files:**
- Create: `docs/superpowers/plans/glb-gate-decision.md`, `js/context3d.js`, `vendor/three/` (3 copied files), `assets/context/license.txt` (from Sketchfab), `assets/context/tesla-2018-model-3.glb` (NOT committed)
- Modify: `index.html` (footer), `README.md` (credit)
- Test: verification commands below (asset download and rendering cannot be TDD'd)

**Interfaces:**
- Consumes: `#locator` and `#cutaway-wrap` DOM ids from Task 8; the import map already in `index.html`.
- Produces: `js/context3d.js` (side-effect module, loaded only when `?context=3d`). Everything in Tasks 1–10 works without this task; skip or defer freely.

- [ ] **HUMAN STEP (Sam):** log in to Sketchfab (free account) and download "Tesla 2018 Model 3" by Ameer Studio in glTF/GLB format from https://sketchfab.com/3d-models/tesla-2018-model-3-5ef9b845aaf44203b6d04e2c677e444f (CC BY 4.0, commercial use allowed — do NOT use rehosts). Place the files: `assets/context/tesla-2018-model-3.glb` and the bundled license file as `assets/context/license.txt` (if Sketchfab delivers a zip: `unzip -o ~/Downloads/tesla-2018-model-3.zip -d assets/context/` and rename accordingly).
- [ ] Verify: `ls -l assets/context/` shows the GLB at 15–30 MB and license.txt; `grep -i -E 'CC|Attribution|Ameer' assets/context/license.txt` prints the license/credit line.
- [ ] Confirm git ignores the mesh: `git check-ignore assets/context/tesla-2018-model-3.glb` → prints the path. `git add assets/context/license.txt` only.
- [ ] **GO/NO-GO GATE (before ANY three.js wiring):** inspect the GLB node tree — drop the file into https://gltf.report in a browser, or run `npx --yes @gltf-transform/cli inspect assets/context/tesla-2018-model-3.glb | head -80`. Question: do separable mesh nodes exist whose names match door/window/glass/handle for the LH front door region?
- [ ] Record the decision in `docs/superpowers/plans/glb-gate-decision.md` (exact template — fill the bracketed fields from the inspection, they are the only permitted edits):

```markdown
# GLB gate decision — 2026-MM-DD

Model: "Tesla 2018 Model 3" by Ameer Studio (Sketchfab), CC BY 4.0. File: assets/context/tesla-2018-model-3.glb ([SIZE] MB).
Node-tree inspection via [gltf.report | gltf-transform inspect].

Decision: [GO — door-region meshes separable | NO-GO — fall back to screen-space hotspot]
Evidence: mesh/node names observed: [PASTE THE RELEVANT NAME LIST]
DOOR_NODE_PATTERN for js/context3d.js: [/door|window|glass|handle/i OR "none — hotspot fallback"]
```

- [ ] Vendor three.js locally (transient install; nothing lands in package.json):

```bash
cd /Users/user/Developer/graphical-troubleshooter
npm install --no-save three@0.166.1
mkdir -p vendor/three/addons/loaders vendor/three/addons/controls vendor/three/addons/utils
cp node_modules/three/build/three.module.js vendor/three/
cp node_modules/three/examples/jsm/loaders/GLTFLoader.js vendor/three/addons/loaders/
cp node_modules/three/examples/jsm/controls/OrbitControls.js vendor/three/addons/controls/
cp node_modules/three/examples/jsm/utils/BufferGeometryUtils.js vendor/three/addons/utils/
rm -rf node_modules
```

- [ ] Verify: `ls vendor/three vendor/three/addons/loaders vendor/three/addons/controls vendor/three/addons/utils` lists the 4 files; `head -c 200 vendor/three/three.module.js` shows the three.js license header.
- [ ] Write `js/context3d.js` (exact content; adjust ONLY `DOOR_NODE_PATTERN` per the gate decision — with a NO-GO pattern that matches nothing, e.g. `/$^/`, the hotspot fallback engages automatically):

```js
// Optional 3D context view, loaded only via ?context=3d (see index.html).
// Requires assets/context/tesla-2018-model-3.glb + license.txt, vendor/three/,
// and a recorded decision in docs/superpowers/plans/glb-gate-decision.md.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// From the GLB gate decision. NO-GO: set to /$^/ so the hotspot fallback engages.
const DOOR_NODE_PATTERN = /door|window|glass|handle/i;

const locator = document.getElementById('locator');
const wrap = document.createElement('div');
wrap.id = 'context3d';
wrap.innerHTML = '<canvas id="context3d-canvas"></canvas>' +
  '<p class="caption"><span class="badge community">Community CC-BY</span> ' +
  '"Tesla 2018 Model 3" by Ameer Studio (Sketchfab), CC BY 4.0 — community model shown for spatial context. ' +
  'It is a Model 3, not a Model Y, and not a Tesla asset. Modifications: repositioned and re-lit for this demo.</p>';
locator.replaceWith(wrap);

const canvas = document.getElementById('context3d-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 16 / 7, 0.1, 100);
camera.position.set(4.2, 1.6, 5.2);
scene.add(new THREE.AmbientLight(0xffffff, 0.9));
const sun = new THREE.DirectionalLight(0xffffff, 1.4);
sun.position.set(5, 8, 4);
scene.add(sun);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.enablePan = false;

const raycaster = new THREE.Raycaster();
const doorMeshes = [];
let model = null;

new GLTFLoader().load('assets/context/tesla-2018-model-3.glb', (gltf) => {
  model = gltf.scene;
  const box = new THREE.Box3().setFromObject(model);
  model.position.sub(box.getCenter(new THREE.Vector3()));
  scene.add(model);
  model.traverse((o) => { if (o.isMesh && DOOR_NODE_PATTERN.test(o.name)) doorMeshes.push(o); });
  if (!doorMeshes.length) addHotspotFallback();
}, undefined, (err) => {
  console.warn('GLB missing or unreadable — keeping page functional without 3D:', err);
  addHotspotFallback();
});

function addHotspotFallback() {
  const btn = document.createElement('button');
  btn.id = 'door-hotspot';
  btn.type = 'button';
  btn.textContent = 'Inspect LH front door →';
  btn.addEventListener('click', goToCutaway);
  wrap.appendChild(btn);
}

function goToCutaway() {
  document.getElementById('cutaway-wrap').scrollIntoView({ behavior: 'smooth' });
}

canvas.addEventListener('click', (ev) => {
  if (!doorMeshes.length) return;
  const r = canvas.getBoundingClientRect();
  const pointer = new THREE.Vector2(
    ((ev.clientX - r.left) / r.width) * 2 - 1,
    -((ev.clientY - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  if (raycaster.intersectObjects(doorMeshes, true).length) {
    model.traverse((o) => {
      if (o.isMesh && !doorMeshes.includes(o)) {
        o.material = o.material.clone();
        o.material.transparent = true;
        o.material.opacity = 0.15;
      }
    });
    setTimeout(goToCutaway, 450);
  }
});

function resize() {
  const w = wrap.clientWidth;
  const h = Math.max(280, Math.round((w * 7) / 16));
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
```

- [ ] Add the community tier to the footer legend — in `index.html`, insert after the Elastic-authored `</div>` inside `.prov-legend`:

```html
    <div><dt><span class="badge community">Community CC-BY</span></dt><dd>Optional 3D context: "Tesla 2018 Model 3" by Ameer Studio, CC BY 4.0 (<a href="https://sketchfab.com/3d-models/tesla-2018-model-3-5ef9b845aaf44203b6d04e2c677e444f" target="_blank" rel="noopener noreferrer">Sketchfab</a>) — a Model 3 community model, modified (repositioned/re-lit), not a Tesla asset.</dd></div>
```

- [ ] Mirror the credit in `README.md` — append:

```markdown
## 3D context model attribution

"Tesla 2018 Model 3" (https://sketchfab.com/3d-models/tesla-2018-model-3-5ef9b845aaf44203b6d04e2c677e444f)
by Ameer Studio, licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
Modifications: repositioned, re-lit, and selectively dimmed for the demo's door-focus interaction.
The GLB is not committed to this repo (see .gitignore); its license.txt lives at assets/context/license.txt.
```

- [ ] Verify both render paths: `open "http://localhost:8080/?context=3d"` → car renders and orbits; door click (GO) dims the body and scrolls to the cutaway, or (NO-GO) the "Inspect LH front door" hotspot button appears and scrolls. Then `open http://localhost:8080/` → no request for the GLB or vendor files occurs (check the server log: only the 7 local requests from Task 8).
- [ ] Verify the GLB stays untracked: `git status --porcelain | grep -c '\.glb'` → `0`.
- [ ] Commit: `git add docs/superpowers/plans/glb-gate-decision.md js/context3d.js vendor/three assets/context/license.txt index.html README.md && git commit -m "phase1: flag-gated CC-BY 3D context (gate-decided door interaction, hotspot fallback)"`

---

### Task 12: Deploy to homeserver:8080 (GATED — requires Sam's explicit push approval)

**Files:**
- Create: none locally; a running static server on the mini.
- Test: curl checks below.

**Interfaces:** consumes the committed branch; the mini's working clone is `~/graphical-troubleshooter` (origin `mini:repos/graphical-troubleshooter.git`, ssh alias `mini`).

- [ ] Preflight: `npm test && npm run build && npm run validate && git status --porcelain` → green and clean.
- [ ] **STOP: ask Sam for explicit go-ahead to push.** Do not run any `git push` without it. If Sam wants it on `main`, merge per his word; default is pushing the branch.
- [ ] Push: `git push -u origin phase1-layered-inspection`.
- [ ] Update the mini's clone: `ssh mini 'cd ~/graphical-troubleshooter && git fetch origin && git checkout phase1-layered-inspection && git pull --ff-only'` → ends at the same SHA as local `git rev-parse HEAD`.
- [ ] Port check on the mini (3000/8000 are taken by other services): `ssh mini 'lsof -nP -iTCP:8080 -sTCP:LISTEN || echo PORT-8080-FREE'` → `PORT-8080-FREE`; if occupied, substitute 8081 below.
- [ ] Start the server: `ssh mini 'cd ~/graphical-troubleshooter && nohup python3 -m http.server 8080 > /tmp/graphical-troubleshooter-8080.log 2>&1 & sleep 1; tail -1 /tmp/graphical-troubleshooter-8080.log'`.
- [ ] Verify from the MacBook (use the same hostname that resolves for `ssh mini`; `homeserver.local` as the mDNS fallback): `curl -s -o /dev/null -w '%{http_code}\n' http://homeserver.local:8080/index.html` → `200`, and `curl -s http://homeserver.local:8080/data/graph.json | node -e "let d='';process.stdin.on('data',(c)=>d+=c).on('end',()=>{const g=JSON.parse(d);if(!g.nodes.some((n)=>n.type==='procedure'))process.exit(1);console.log('graph OK:',g.nodes.length,'nodes')})"` → `graph OK: …`.
- [ ] Optional 3D on the mini: the GLB is gitignored, so copy it deliberately (never via git): `scp assets/context/tesla-2018-model-3.glb mini:graphical-troubleshooter/assets/context/`. Skip if the demo runs from the MacBook.
- [ ] Final acceptance: run the Task 10 browser walk against `http://homeserver.local:8080/` — all points pass.
- [ ] Note for later (not this plan): wrap the server in a launchd plist once the demo stabilizes, per DEMO-PLAN section 5.

---

## Done when

All spec acceptance criteria (SPEC section 9) check out: tests green, deterministic committed `graph.json`, validated 7-layer stack, the user steps through 7 real physical layers with narration and real side-panel data on homeserver:8080, three-tier provenance visible, zero Tesla pixels anywhere, and the 3D garnish either working behind its flag or cleanly absent.
