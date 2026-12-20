# Research: Illustration Assets in the LH Door Cluster Corpus (1145 + 1150)

Date: 2026-08-21. Scope: the 28 page JSONs of the demo subset (21 core + 7 reference, GUIDs per `docs/distilled/tesla-corpus-notes.md`) in `/Users/user/Developer/claudeExplore/packages/ingestor/raw/tesla_service_manual/`. Question: what illustration assets exist, are they fetchable, and can they ground a layered visual of the door assembly?

## 1. Inventory

All 28 files present. Counting the `images[]` field (crawler-captured `{src, alt, title}`) and cross-checking against `rawHtml` `<img>` tags:

| Scope | Unique content-image URLs | .jpg | .png | .gif |
|---|---|---|---|---|
| 21 core pages (1145 + 1150) | **93** | — | — | — |
| All 28 pages (incl. 7 refs) | **119** | 48 | 70 | 1 |

Per-page unique content images (icons excluded):

| Page | Unique imgs |
|---|---|
| 1145 section index | 6 |
| Apply WD-40 to Door Handle Pivot Pins | 2 |
| Door Handle Outer - Passive - LH - Front (R&I) | 6 |
| Sensor - Ext Door Handle - Front - LH (R&R) | 4 |
| Rear Door Handle Sensor - LH (R&R) | 3 |
| Handle - Ext Release - Door - Rear - LH (R&R) | 6 |
| 1150 section index | 10 |
| Closeout Panel - Front Door - LH (R&R) | 11 |
| Window Regulator Closeout - Rear Door - LH (R&R) | 17 |
| Regulator Mechanism - Front / Rear - LH (R&R) | 2 each |
| Regulator Motor - Front / Rear - LH (R&I) | 4 each |
| Regulator Motor - Front / Rear - LH (R&R) | 1 each |
| Window Regulator (Recalibrate) | **0** |
| Glass - Door - LH - Front / Rear (Adjust) | 8 / 9 |
| Glass - Door - Front (Premium R&R / Standard R&I) | 10 each |
| Glass - Door - Rear - LH (R&R) | 6 |
| Glass Run Seal - Front Door - LH (R&R) | 4 |
| 7 reference pages | 0–3 each, except Personal Protection (20 PPE figures) |

Chrome/noise (excluded above): `img/icon-mobile-capable.svg`, `img/icon-not-mobile-capable.svg`, `img/torque.png`–`torque3.png`, `img/spritemap.svg`. The ~64–79 `<svg>` tags per page in `rawHtml` are ALL site chrome (Tesla logo, nav icons via spritemap) — **zero content SVGs; no vector illustrations exist in the manual**. The lone `.gif` (`GUID-F15938D7-…-online-en-US.gif`) is the WD-40 door-handle animation, shared by the 1145 index and the WD-40 page.

## 2. URL pattern and in-page anatomy

- **Pattern:** content images are `GUID-<UUID>-online-en-US.jpg|.png|.gif` in the **same directory as the page** (`https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/`). In `rawHtml` the `src` is **relative** (`GUID-…-online-en-US.png`); the `images[]` field holds the browser-resolved **absolute** URL. Image UUIDs are unrelated to page GUIDs.
- **`alt` and `title` are empty on every content image** — semantics must come from surrounding markup, which is rich:
  - **Hero image** — every procedure page opens with `<p class="shortdesc"><img class="image" src="…jpg">`: one clean render of the component being serviced. Section-index pages (1145/1150) aggregate the child pages' hero jpgs as topic thumbnails.
  - **Step illustrations** — `li.li.step > span.ph.cmd` (the step command text) followed by `div.itemgroup.stepxmp > button[data-tds-open-modal="img-modal"] > img.image` (mostly .png). One image per illustrated step, mechanically pairable with its step text.
  - `<figure class="fig fignone">` appears only on Glass (Adjust), DTCs, Diagnostic Connector, Personal Protection — **no figcaptions anywhere**.
  - Each content image occurs **twice in the DOM** (step + lightbox modal copy) — hence mirrored duplicates in `images[]`; dedupe by URL.
- **Type reading** (from markup convention; bytes not inspectable locally): hero .jpgs are component renders/photos; step .pngs are the manual's grayscale CG **step illustrations with callout arrows** (in-situ views at each disassembly state). These are step/state illustrations — **not exploded views, not cutaways, no numbered-callout parts diagrams** in this cluster.

## 3. Fetchability — verified 2026-08-21

The corpus stores **URLs only; zero image bytes** (crawler deliberately skipped downloads). WebFetch spot-check:

| Sample URL | Result |
|---|---|
| `https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/GUID-0827B20F-34D7-4127-A498-337081BBB535-online-en-US.jpg` (motor R&I hero) | **HTTP 403** |
| `https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/GUID-7ED9E652-73A6-4C5B-8D59-77F804BBEB42-online-en-US.png` (closeout step) | **HTTP 403** |
| `https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/GUID-9E729FD5-522F-4317-BE66-75DD98F1A921-online-en-US.jpg` (1150 index) | **HTTP 403** |
| `…/GUID-85E135ED-….html` (an HTML page, as control) | **HTTP 403** |

The HTML control also 403s ⇒ **site-wide bot protection against non-browser clients**, not image-specific auth. This is exactly why the original crawl needed Playwright. Consequences:

- Plain HTTP (curl/WebFetch/build-script `fetch`) **cannot** retrieve images today.
- Hot-linking `<img src="https://service.tesla.com/…">` from the demo page *might* render in a viewer's real browser, but is unverifiable without browser automation, fragile, and breaks the offline/static-serving constraint. Don't rely on it.
- **Obtaining bytes requires extending `tools/crawl_tesla_manual.cjs`** to save images from inside the Playwright browser context (in-page fetch of the blob, or response interception) during a page visit. 93 unique files for the core cluster at the existing 1.2 s polite delay ≈ **~2 minutes of crawling** — trivially polite.

## 4. Layered-visual assessment

**Can a layered visual of the door assembly be assembled? Yes — as a layer-per-image navigation stack, not as registered overlays.**

- The cluster's hero images map ~1:1 onto the door's physical layer stack, and the R&R/R&I "See X" chain *is* the disassembly order: door trim (external ref) → **closeout panel** (`ECB7EA37`) → **regulator mechanism** (`55D9A846`) → **regulator motor** (`0827B20F`) → **door glass** (`FA569860`) → **glass run seal** → outer-skin layer (**handle** `D3AD0380`, **handle sensor**). ~10–15 hero images cover every layer; the 1150 index page alone carries 10 of them.
- Step .pngs add in-situ views *at* each layer boundary (e.g. "Release the hook and datums (x3) that attach the window regulator to the closeout panel" → its png shows exactly that interface). Step-text → image pairing is mechanical (`li.step` parse), so each image is semantically grounded despite empty alts.
- **Limits:** images are independent raster renders with differing viewpoints/crops — they cannot be stacked as aligned translucent overlays, and there is no single exploded-view master diagram to slice. A "peel the layers" interaction = swapping one representative image per layer (curated once, ~30 min by hand), optionally with the graph highlighting the matching component node.
- **Fallback that needs no Tesla bytes:** an original Elastic-drawn schematic door cross-section (SVG) as the layered visual, with corpus images used only as drawing reference — sidesteps both the 403 problem and redistribution.

## 5. Recommendations

1. **Re-crawl is needed if Tesla images are wanted** — corpus has no bytes and direct HTTP is 403. Extend the existing Playwright crawler (keep 1.2 s delay) to save the ~93 core-cluster images in-context; visit only the 21 pages. Note: this research session performed no browser automation; this is future work.
2. Dedupe `images[]` by URL and drop the `img/` icon paths during ingestion; bind step .pngs to their `span.ph.cmd` text for captions/tooltips.
3. **IP caution:** the manual is openly published but images remain Tesla copyright. A handful of attributed images in a private demo is low-risk; committing 93 files to the repo or public serving deserves a deliberate decision. `docs/DEMO-PLAN.md` currently lists image download as a non-goal — revisit only at Phase 3/4, or take the original-SVG fallback.
4. If images stay out of scope, the demo loses nothing structurally: hero-image URLs can still decorate side panels later, and the layer stack itself is already fully expressed by the See-X procedure chain in the graph.
