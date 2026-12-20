# Research: Openly Licensed Tesla Model Y / Model 3 3D Models for the Browser Demo

Researched 2026-08-21 (web-only verification via search + page/API fetch; **no files downloaded**). Goal: a GLB/glTF usable in three.js / model-viewer for the graphical-troubleshooter demo, ideally with a multi-mesh scene graph (separable doors/parts) so graph nodes can map to 3D geometry.

**Verdict: viable.** At least two CC-Attribution (commercial-use-allowed) candidates exist, one with *proven* separable parts.

## Candidates (verified)

### 1. Tesla 2018 Model 3 — Ameer Studio (Sketchfab) — RECOMMENDED

- **URL:** https://sketchfab.com/3d-models/tesla-2018-model-3-5ef9b845aaf44203b6d04e2c677e444f
- **License:** CC Attribution (CC BY 4.0) — commercial use allowed. Verified on page and via Sketchfab API.
- **Format:** Sketchfab free download (account required); Sketchfab serves an auto-converted glTF/GLB for all downloadable models. A GLB export of this exact model is `public/car-models/tesla-model-3-2018.glb` (~21.6 MB) in the repo below.
- **Size:** 684.3k triangles / 364.4k–394k vertices (page vs API differ slightly). ~21.6 MB as GLB. 38,300+ downloads.
- **Separability — CONFIRMED multi-mesh:** [jamesalmeida/tesla-infotainment](https://github.com/jamesalmeida/tesla-infotainment) (React/three.js) uses this model and toggles **frunk and trunk open/closed and turn signals/hazards independently** (Shift+F / Shift+T keybinds) — impossible with a fused shell. Wheels almost certainly separate as well. Interior detail level unverified (its README's "Model Y" wording is loose; the shipped GLB filename and credit are Ameer Studio's 2018 Model 3).
- **Caveat:** it's a Model 3, not a Model Y (fallback per task). Visually close for a door/window troubleshooting demo.

### 2. Tesla Model Y 2021 — user 763468712 (Sketchfab) — the Model Y option

- **URL:** https://sketchfab.com/3d-models/tesla-model-y-2021-c0a86cac582d4b33aba0fb1b1912d970
- **License:** CC Attribution (CC BY 4.0) — API-verified: "Author must be credited. Commercial use is allowed."
- **Format:** Sketchfab free download → glTF/GLB. A third-party rehost on FetchCFD confirms GLB/glTF exports exist.
- **Size:** **2.43M triangles / 1.25M vertices** — heavy for a lean static demo (FetchCFD lists the project at ~130 MB; the GLB will be tens of MB). 19 materials, 0 textures (untextured, material-colored), 0 animations. 1,400+ downloads.
- **Separability — UNVERIFIED.** 2.4M tris + 19 materials strongly suggests interior geometry and per-material part groups, but nothing on the page or in dependent projects proves independent door/trunk nodes. Would need a download + gltf.report inspection to confirm.
- **Caveat:** rehosts add terms the original doesn't have (FetchCFD forbids AI-dataset use) — download from the Sketchfab original only.

### 3. Tesla M3 model — wintrez (Sketchfab) — lightweight alternate

- **URL:** https://sketchfab.com/3d-models/tesla-m3-model-3a602469d7874d1397efa67182198705 (uid `3a602469d7874d1397efa67182198705` from Sketchfab search API)
- **License:** CC Attribution — API-verified.
- **Format:** Sketchfab free download → glTF/GLB.
- **Size:** 247k triangles / 170k vertices — lightest permissively-licensed option found.
- **Separability — UNVERIFIED.**

### 4. 2025 Tesla Model Y / 2026 Model Y Performance — BloxBloger (Sketchfab) — EXCLUDED

- **URLs:** https://sketchfab.com/3d-models/2025-tesla-model-y-619601e7800d418da5922c4fa7833f74 , https://sketchfab.com/3d-models/2026-tesla-model-y-performance-8a0bc252f9da4015a02a7bd99efd4847
- **License:** **CC Attribution-NonCommercial** (both, API-verified). The Elastic Engineering demo is commercial-adjacent (pitch material for a for-profit LLC) — **NC forbids this use.** Do not use. Same exclusion applies to iSteven's 2019 Model Y (`b65e0d95…`, also CC BY-NC).
- Otherwise attractive: current-gen body style, demo-friendly 307k/346k triangles.

## License obligations (for the ones we can use)

CC BY 4.0 requires, for candidates 1–3:

- Credit the author (Ameer Studio / 763468712 / wintrez), link the source model page, name the license, and note any modifications. Sketchfab bundles a `license.txt` with each download containing the exact credit line — keep it beside the GLB and mirror it in the demo UI (e.g. footer of the side panel) and README.
- No sublicensing restrictions; commercial use and derivatives allowed. Fits the existing provenance discipline (Tesla-derived vs Elastic-authored vs **third-party CC-BY model**, each labeled).
- Trademark note (not a license issue): these are fan-made models; the demo should present them as community models of a Tesla vehicle, not official Tesla assets — consistent with how the manual text is already attributed.

## Recommendation

Phase-appropriate pick: **Ameer Studio Model 3 GLB** — proven multi-mesh (frunk/trunk toggle in a real three.js project), browser-friendly at ~21.6 MB/684k tris, CC BY, and its GLB export is already observable in the tesla-infotainment repo for structure reference. If the demo must show a Model Y silhouette, download candidate 2 and inspect the node tree (gltf.report / three.js editor); accept it only if doors/glass are separate nodes and after decimation (2.4M tris is over budget for a static page on homeserver:8080). Decide at download time; nothing was downloaded during this research.

## Sources

- Sketchfab model pages and public data API (`api.sketchfab.com/v3/models/{uid}`, `/v3/search?downloadable=true`) — licenses, face/vertex counts, material counts.
- https://github.com/jamesalmeida/tesla-infotainment — GLB path/size + part-toggle evidence (repo itself has no LICENSE file; its code is not needed, only cited as evidence).
- https://github.com/tomfanhm/tesla (MIT) — second project using the Ameer Studio model, attribution pattern reference.
- https://fetchcfd.com/view-project/3029-tesla-model-y-2021-3d-model — GLB/glTF availability + size signal for candidate 2 (do not source from here; added restrictions).
