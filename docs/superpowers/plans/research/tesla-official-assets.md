# Tesla Official Visual Assets — Research Findings

Research date: 2026-08-21. Method: WebFetch/WebSearch only (no browser automation, per task constraints). Question: beyond the crawled Model Y service manual, does Tesla openly publish visual assets (exploded views, renders, diagrams) that the layered demo can embed?

**Bottom line: no Tesla-published diagram carries a license permitting reuse in a public Elastic Engineering demo. Every official channel either prohibits commercial/marketing reuse outright or grants no rights at all. The demo's existing pattern — metadata + deep links to live service.tesla.com pages, no embedded images — is the correct and only clean posture.**

## 1. EPC / Parts Catalog (epc.tesla.com)

### Direct verification (HTTP-level, 2026-08-21)

| URL | Result |
|---|---|
| `https://epc.tesla.com/` | WebFetch timeout at 60 s (twice) — connection hangs for non-browser clients |
| `https://epc.tesla.com/en-US/landingpage` | Timeout, same behavior |
| `https://parts.tesla.com/en-US/landingpage` | HTTP 403 |
| `https://epc.tesla.cn/en-US/landingpage` | **200 OK, no login redirect** — but serves only a JS SPA shell titled "Parts Catalog"; all catalog content (and any login gate) renders client-side, invisible to WebFetch |

Tesla's bot management (the same reason `tools/crawl_tesla_manual.cjs` needed Playwright) blocks all non-browser access to `*.tesla.com`. **Login-wall status could not be conclusively verified without a browser**, which this task was barred from using. The one server that answered (epc.tesla.cn) does *not* force a server-side login redirect, weak evidence that the catalog is still browsable anonymously in a real browser.

### Secondary-source picture

- Tesla opened the EPC to public browsing as part of its right-to-repair posture; exploded-view diagrams + part numbers browsable for **Model S, 3, X, and Y** without login. Ordering requires a service.tesla.com account; many components are released only against a service ticket ([Teslarati](https://www.teslarati.com/tesla-enables-right-to-repair-by-opening-parts-catalog-to-public/), [TMC](https://teslamotorsclub.com/tmc/threads/parts-catalog-open-for-general-access.133463/), [Tesla Owners Online](https://www.teslaownersonline.com/threads/tesla-epc-parts-catalog-now-open-to-general-public.9462/)).
- Wrinkle: forum reports from **May 2024** of "general public" account status being revoked ("You are forbidden to view this resource") and mentions that the "general public" entry button disappeared / the catalog moved domains (epc → parts.tesla.com landing page exists). Recent third-party guides (2025–26) still describe anonymous browsing as working ([kylinevparts](https://kylinevparts.com/tesla-parts-catalog/), [TMC ordering thread](https://teslamotorsclub.com/tmc/threads/how-to-order-through-electronic-parts-catalog-epc.321854/)).
- Model Y door exploded views: the EPC is VIN-driven and does contain door-area exploded diagrams per the third-party guides; no one reports Model Y doors as excluded. High confidence they exist, unverified first-hand.

### Usability for the demo

Even if anonymously browsable, EPC diagrams are unusable as embedded demo assets:

1. **EPC has its own Terms & Conditions** (`service.tesla.com/docs/Public/epc/TermsAndConditions/GENERAL_PUBLIC_en-US.pdf` and `NON_TABS_en-US.html` — both 403 to non-browser fetch, contents unverified) which will mirror the service-site terms; nothing anywhere suggests a reuse grant.
2. Diagrams render inside the SPA; extracting them would require browser automation and scraping — against both this project's crawl-politeness rule and the terms.
3. **Linking out** to an EPC view for "order the part" flavor in the demo is fine and cheap.

## 2. service.tesla.com Terms — reuse of manual content/illustrations

The governing docs are 403 to non-browser clients, but their operative text is well attested via quotes in forum/legal discussions ([TMC service-manual thread](https://teslamotorsclub.com/tmc/threads/i-have-obtained-a-service-manual.59682/), [Service Website T&C PDF](https://service.tesla.com/docs/Public/Terms_And_Conditions/Service_Website_Terms_and_Conditions_20131128.pdf)):

- Users "may download and print **one copy** of information from the Site for **personal use** during the term of your subscription, provided that you keep intact all copyright and other proprietary notices."
- The subscription "allows your **personal** access to view the Information and is **not a site license** or group account."
- "**USE OF THIS SITE OR OF THE INFORMATION FOR MARKETING PURPOSES IS STRICTLY PROHIBITED. UNAUTHORIZED DOWNLOADING IS PROHIBITED.**"
- Accounts showing excessive traffic may be permanently disabled without notice.
- The manuals' own copyright notice: "This material **may not be modified, reproduced or copied, in whole or in part, without the prior written permission** of Tesla, Inc. and its licensors."

**Right-to-repair context:** right-to-repair law (MA etc.) compels Tesla to make the information *accessible* — it does not re-license the content for republication. Tesla complied by making manual access free in North America (since 2022) and opening the EPC; the copyright terms above still govern reuse. There is no publication/demo carve-out.

Implications for the demo (an Elastic Engineering pitch = marketing use):

- **Embedding Tesla's procedure photos/illustrations in the public demo is expressly against the terms** — both the marketing prohibition and the no-reproduction copyright notice. The corpus's `images[]` URLs (`GUID-…-online-en-US.jpg`) should stay unfetched; DEMO-PLAN already lists image download as a non-goal. Hotlinking Tesla-hosted images is the same reproduction/display problem plus a fragile dependency — don't.
- **Deep-linking to live service.tesla.com pages is safe** (already the plan: `source_url` per procedure node) — sending viewers to Tesla's own free-access pages is exactly what right-to-repair publication supports.
- **Extracted facts** (FRT hours, correction codes, torque values, procedure titles, cross-reference structure) are factual data, not creative expression; the demo's small hand-verified subset with explicit Tesla-provenance labeling and per-node source links is a defensible posture. Keep the provenance layering (Tesla-derived vs Elastic-authored overlay) exactly as DEMO-PLAN specifies — it is the legal story, not just the pitch story.

## 3. Other official Tesla open sources

| Source | What it is | Verdict |
|---|---|---|
| **github.com/teslamotors** (65 repos) | Software: light-show, vehicle-command, fleet-telemetry, linux, informed, etc. | No vehicle diagrams or renders. Not relevant |
| **`teslamotors/roadster` repo + service.tesla.com/roadster** ("fully open source" Roadster, Nov 2023) | 5 CAN DB files (~339 KB), a 309 MB diagnostic ISO, 2 PDF quick-guides; 5 R&D doc packages (Battery Monitoring Board, VDS, HVAC, Diagnostic SW, Design Docs) behind Tesla login | **No open-source license attached — only a liability disclaimer; Tesla grants no right to copy, modify, or redistribute** ([Electrek audit, Jul 2026](https://electrek.co/2026/07/24/tesla-open-source-model-s-x-roadster-release-audit/)). Also Roadster-only — nothing for Model Y. Unusable |
| **Musk's Jul 2026 promise to "open source" Model S/X** | Announcement only, Roadster release cited as template | Nothing shipped; prior template had no license. Ignore until real |
| **tesla.com/presskit** | Hi-res product glamour photos | License: news media only, "not for publication covers, advertising, promotion or commercial purposes," images remain Tesla property, credit required. A pitch demo is promotional → unusable. Also no technical diagrams anyway |
| **Owner's manuals** (tesla.com/ownersmanual/modely, openly indexed PDFs) | Free, no login (in a browser; 403 to non-browser clients), contain official line-art of doors/windows/controls | Same copyright notice as service manuals ("may not be modified, reproduced or copied… without prior written permission"). Readable/linkable, not embeddable |
| **Wiring diagrams / Body Repair tech notes** on service.tesla.com | Free access (same right-to-repair posture) | Same terms as service manual. Link-only |

## Recommendation for the layered demo

1. **Ship Phase 1–3 with zero Tesla-hosted pixels**, exactly as DEMO-PLAN stands: graph + metadata + side panel + `source_url` deep links. The demo's value claim (graph structure over flat manuals) doesn't need Tesla's images.
2. Where the pitch wants visual richness, use **Elastic-authored schematics** (simple SVG door/regulator line art drawn in-house, styled to the graph) — provenance-clean, and it demonstrates the "overlay" authoring capability that is the actual product.
3. Optionally add an **"Open exploded view in Tesla Parts Catalog" outbound link** per component node (verify the target URL scheme manually in a browser first, since EPC deep-link stability is unverified).
4. If embedded manual imagery ever becomes pitch-critical, the path is **written permission from Tesla** — not a workaround.

## Open items (need a human with a browser, 5 min)

- Confirm epc.tesla.com anonymous browsing currently works from a US IP, and capture the deep-link URL format for a Model Y front-door exploded view.
- Skim the live EPC T&C (`GENERAL_PUBLIC_en-US.pdf`) to confirm it matches the service-site terms pattern.
