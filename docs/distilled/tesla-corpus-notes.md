# Tesla Service Manual Corpus — Distilled Notes

Mapping of the crawled Tesla Model Y 2025 service-manual corpus for the graphical-troubleshooter demo.

## Corpus Location and Size

- **Path:** `/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual/`
- **Contents:** 220 page JSON files + `_manifest.json` (221 files total), **98 MB on disk**
- **Source:** `https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/` (crawled 2026-04-16)
- **Crawler:** `/Users/user/Developer/graphical-troubleshooter/tools/crawl_tesla_manual.cjs` (Playwright BFS from `index.html`, 1.2 s polite delay, in-scope links only)
- Filenames are the URL path sanitized: `docs_ModelY_ServiceManual_2025_en-us_GUID-<UUID>.html.json`. The GUID in the filename equals the page's canonical DITA topic id and appears in heading `id` attributes and internal `href`s — so cross-page links resolve to filenames trivially.

## Capture Format (per-page JSON schema)

Each file is one JSON object produced by `extractPageData()` in the crawler:

| Field | Type | Notes |
|---|---|---|
| `url` | string | Canonical page URL |
| `title` | string | `document.title` — e.g. `"Window Regulator Motor - Front - LH (Remove and Replace)"` |
| `headings` | `{level, text, id}[]` | h1–h6; `id` embeds the topic GUID; includes empty nav headings (filter blanks) |
| `textContent` | string | `innerText` of `<main>` (fallback body), capped 50 k chars. **Median ~2 k chars, max ~38 k** — pages are short; procedure steps ARE captured, including collapsed "Expand All" step lists |
| `links` | `{text, href}[]` | ~1,200 per page — dominated by the full sidebar TOC. In-content "See X" cross-references are in here too; disambiguate by matching against `textContent` |
| `tables` | `string[][][]` | Cell text per table. Torque-spec tables come through cleanly (Description / Torque Value / Recommended Tools / Reuse-Replace / Notes) |
| `images` | `{src, alt, title}[]` | **URLs only — image bytes were NOT downloaded.** Procedure photos are `GUID-…-online-en-US.jpg` on service.tesla.com; icons (`icon-mobile-capable.svg`, `torque*.png`) are noise |
| `breadcrumbs` | string[] | **Empty on every page** — the site has no breadcrumb markup the crawler recognized. Section membership must come from section-index pages or the nav tree |
| `rawHtml` | string | `outerHTML` capped at 200 k chars. **All 219 GUID pages hit the cap**, but truncation only clips the tail of the giant sidebar nav — main article content starts ~17 k chars in and is intact. This repeated nav HTML is why the corpus is 98 MB |

`_manifest.json`: `{source, base_url, crawled_at, total_pages: 220, pages: [{url, title, headings(≤5), breadcrumbs, file, crawled_at}]}`.

### Recurring page anatomy (procedure pages)

Title → Mobile Capable / Not Mobile Capable badge → Correction code + FRT (flat-rate time) → boilerplate NOTEs (Flat Rate Times / Personal Protection / Ergonomic Precautions) → optional changelog lines → optional Torque Specifications table → **Remove** step list → **Install** step list. Steps carry NOTE/WARNING/CAUTION/TIP callouts, torque values inline, and `See <Procedure Name>` cross-references. "(Remove and Replace)" pages are often thin wrappers that delegate to a "(Remove and Install)" page plus a follow-up (e.g. recalibration) — a natural procedure-dependency graph.

## Topic Coverage Map

The BFS covered the manual's front matter and the first three repair chapters, then stopped at 220 pages. Rough breakdown:

| Area | Approx. pages | Contents |
|---|---|---|
| Front matter / General | ~10 | index, Release Notes, General Information, How to Use this Manual, Abbreviations, Warranty Regions, Mobile Service Indicator |
| INTRODUCTION / BEST PRACTICES | ~15 | Precautions (General, Electrical, Environmental, Ergonomic, Personal Protection, SRS/Airbag, A/C), Fitting Instructions, Locking Devices, Oil Seals, Consumables |
| TECHNICAL DATA | ~15 | Torque specs (Body / Closures / Exterior Fittings), Fluids and Capacities, Tire Pressures, Panel Alignment, Wheel Alignment, Flat Rate Times, plus thin per-system data stubs (Electrical, Brakes, Suspension, Wheels) |
| IDENTIFICATION NUMBERS | ~8 | VIN, serial numbers, labels, paint codes, drive unit number |
| 00 – Inspection and Service | ~15 | 0001 Maintenance (Vehicle Health Check, service intervals, WD-40 handle maintenance), 0002 Firmware (Software Update, Touchscreen Reinstall, Gateway Unlock/Config), 0005 Service Modes (Service Mode, Service Mode Plus, Toolbox, **Diagnostic Trouble Codes (DTCs)**, Diagnostic Connector Location, Multimeter LoZ) |
| 10 – Body | ~75 | 1000 Vehicle Lifting, 1001 Bumper/Fascia (largest cluster — front/rear fascias, Standard vs Performance variants), 1010 Body Panels (beams, crush cans, brackets, fender), 1020 Windshield & Body Glass (windshield LHD/RHD, roof/backlite/quarter glass, chip & scratch repair) |
| 11 – Closures | ~65 | 1120 Trunk/Liftgate (~15 pp), 1133 Closure Assist Mechanisms & Hinges (hood latch/strut/hinge, door hinges, check straps, strikers), **1145 Exterior Door Handles (5 pp)**, **1150 Door Glass and Regulators (15 pp)**, 1170 Seals Body Closures |
| 12 – Exterior Fittings | ~15 | Wheel arch liners, tow hitch covers, spoilers, active grille shutter, splitters |

**Not crawled** (BFS never reached them; they appear only as sidebar-nav links): HVAC/thermal, powertrain/drive units, HV battery, low-voltage electrical procedures, interior trim, seats, restraints, infotainment, chassis/brake/suspension procedures. `CHARGING` exists as a 17-char stub. Consequently a few cross-references dangle (see below).

## Diagnostic / Troubleshooting Content

There are no dedicated symptom→cause troubleshooting trees in this slice; the diagnostic value is in:
- **DTC reference** (`GUID-BB78BE60…`): DTCs vs alerts, latching behavior, viewing via Service Mode `Tools > Alerts & DTCs`, clearing via Toolbox `PROC_X_CLEAR-DTCS`
- **Service Mode / Service Mode Plus / Toolbox / Diagnostic Connector / Multimeter (LoZ)** reference pages
- **Vehicle Health Check** (`GUID-2FBAFF89…`): a long multi-system inspection checklist with pass/fail branches (e.g. suspension quick check → runout test on failure)
- Maintenance procedures written against known field failure modes (e.g. WD-40 on handle pivot pins to prevent ice-immobilized handles)
- Procedure interlinks (`See X`) + FRT/correction codes — ideal edges and node metadata for a graph UI

## Recommended Demo Subset: LH Door Cluster (sections 1145 + 1150)

**Pick: Exterior Door Handles + Door Glass and Regulators — 21 core files, ~1 MB of usable content.** Why this over liftgate/hood (bigger but repetitive R&R of trivial parts) or fascia (no diagnostics angle):

1. **Real troubleshooting narratives:** window won't move → Recalibrate; handle frozen in winter → WD-40 maintenance; handle unresponsive → handle-sensor R&R; glass misaligned/wind noise → Adjust procedures.
2. **Dense, mostly closed cross-reference graph:** sensor R&R → closeout-panel R&R → door glass R&R + regulator motor R&I → recalibrate. Wrapper (R&R) → worker (R&I) → follow-up (Recalibrate) chains demonstrate graph value immediately.
3. **Rich node metadata:** FRTs, correction codes, Mobile-Capable flags, torque tables, tool callouts, WARNING/CAUTION severity.
4. **Small enough to hand-verify**, self-contained enough to demo without the other 200 pages.

### Core files — 1145 Exterior Door Handles (6)

| Page | File |
|---|---|
| 1145 section index | `GUID-43CF5706-79C5-42C3-BDAB-CCC17CDD4F16` |
| Apply WD-40 to Door Handle Pivot Pins (Maintenance) | `GUID-46793B30-35E3-438B-BF51-4D723C823197` |
| Door Handle Outer - Passive - LH - Front (R&I) | `GUID-16C00965-038B-4F9E-8C19-4687F4B59D05` |
| Sensor - Exterior Door Handle - Front - LH (R&R) | `GUID-DCE46D30-A834-4EFF-86AB-5109C021670C` |
| Rear Door Handle Sensor - LH (R&R) | `GUID-4E12F3E5-2FA8-4373-8B78-06B9FE27A7F2` |
| Handle - Exterior Release - Door - Rear - LH (R&R) | `GUID-63A8C204-AA88-46FB-A006-92CC5BBB0F22` |

### Core files — 1150 Door Glass and Regulators (15)

| Page | File |
|---|---|
| 1150 section index | `GUID-D5F92D7C-D501-48DF-9C55-9ACCB87C959B` |
| Closeout Panel - Window Regulator - Front Door - LH (R&R) | `GUID-3CE068E7-FC1E-423F-BEB2-28672DEF4E9A` |
| Window Regulator Closeout - Rear Door - LH (R&R) | `GUID-C59053F3-0E0B-4F6B-BDF2-121050DDC23A` |
| Window Regulator Mechanism - Front Door - LH (R&R) | `GUID-800A2FB3-5649-4A79-BF0D-E7EB60207751` |
| Window Regulator Mechanism - Rear Door - LH (R&R) | `GUID-3D2D69DA-D6C7-427E-97CD-933CF19F2557` |
| Window Regulator Motor - Front - LH (R&I) | `GUID-85E135ED-A72C-4967-B7BB-CD1B40E16EDE` |
| Window Regulator Motor - Front - LH (R&R) | `GUID-B678C0FE-FF46-4BC4-A1BF-73D2C68647F3` |
| Window Regulator Motor - Rear - LH (R&I) | `GUID-9F258785-7D3D-4EE8-9D96-FBD098F0A840` |
| Window Regulator Motor - Rear - LH (R&R) | `GUID-4712DFEB-8F68-48D6-BDFD-1713DE45E2BE` |
| Window Regulator (Recalibrate) (Maintenance) | `GUID-BE32E0AF-0533-4A13-9A38-3483E21D6591` |
| Glass - Door - LH - Front (Adjust) | `GUID-2E70381F-A74A-4645-B4C6-DE7A13D8C008` |
| Glass - Door - LH - Rear (Adjust) | `GUID-18005444-21E0-41CD-BBF7-EDF8366229F8` |
| Glass - Door - Front - LH (Premium) (R&R) | `GUID-B1479C25-E921-47DA-B9DA-228C453BE922` |
| Glass - Door - Front - RH (Standard) (R&I) | `GUID-A27CEFD2-77C4-4FAA-9C56-924BA55D8DEE` |
| Glass - Door - Rear - LH (R&R) | `GUID-8F6C6C6A-A4EC-44C9-90A6-F50FB3B3499A` |
| Glass Run Seal - Front Door - LH (R&R) | `GUID-2DD95E3C-29F3-40C8-8B06-6BDC049197A9` |

(Full filenames: prefix each GUID with `docs_ModelY_ServiceManual_2025_en-us_` and suffix `.html.json`.)

### Supporting reference pages (7, optional but cheap)

| Page | File |
|---|---|
| Diagnostic Trouble Codes (DTCs) | `GUID-BB78BE60-83DF-49A9-9623-5A2CA9A29A5C` |
| Service Mode | `GUID-83121A51-E758-4D44-9A58-CCA6903A8CA7` |
| Toolbox (Connect and Disconnect) | `GUID-185A6309-EC80-4C7E-9144-3AC8F3ADB865` |
| Diagnostic Connector Location | `GUID-0A13F46A-3C22-4AFB-86FB-407710604FB0` |
| Flat Rate Times | `GUID-1985E7C9-F23B-4F7E-BCFB-04586601E909` |
| Personal Protection | `GUID-09B3A9A0-CAB6-493D-AC2B-B805BE3BAE95` |
| Ergonomic Precautions | `GUID-5D2F94A7-A5CB-45A6-9CC1-2C14B3CF7ECB` |

### Known dangling references in this subset

Referenced by subset procedures but **not in the corpus** (interior/electrical sections were never crawled) — model as external/leaf nodes: `Door Trim - Front - LH (Remove and Replace)`, `LV Power (Disconnect and Connect) (Modify)`, `Door Pressure Sensor (Remove and Replace)`, `Speaker - Front Door (Remove and Replace)`.

### Ingestion tips

- Parse the article body from `rawHtml` (content precedes the nav; the 200 k cap only truncates nav) or use `textContent` + `tables` for a fast first pass.
- Build edges by scanning `textContent` for `See <title>` and resolving against manifest titles, or by intersecting `links[].href` GUIDs with in-content anchors.
- LH/RH: the manual documents LH and notes RH is mirrored — one graph per side is unnecessary.
- Images require fetching from service.tesla.com at demo-build time (or omit; procedures read fine without them).
