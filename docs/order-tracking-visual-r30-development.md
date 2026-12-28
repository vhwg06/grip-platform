# R30 scoped Order Tracking safe-failure visual development

Base: exact R29 commit `33023d0025bb335431420fb5a5b6c2f1b1d0c417`, tree `bea39639c8a1b238d0fa28fc47fd374af5947443`. Isolated development frontend and fresh loopback R29 API/PostgreSQL/Redis, no frozen runtime changes.

Source tier: already-materialized corroborated native composite crops from Order board 967:5017, initial 967:5027 (720×760) and 967:5028 (390×760), safe failure 967:5029 (720×760) and 967:5030 (390×760). Derived structural references, not direct child-frame screenshots; no pixel-exact claim, no source retrieval or image transfer. Actual prior independent R28 QA reported safe generic 404 but unstructured error below CTA, desktop smaller inset, mobile full-width CTA.

## Implementation
- Scope only tracking route in Orders. Preserve public header, valid existing own-history link (moved beneath form), success projection, input requirements and lookup adapter. No new route, contact/support link, contact mechanism or order fields. Preserve actual keyboard focus treatment; aria-disabled/pending guard prevents repeated submit while an in-flight request remains pending.
- Actual SRS ORD-PUB-ACC-002 specifies reference plus purchaser email **OR** phone captured at purchase. Current live contract uses the latter. Keep actual phone wording/type and required inputs rather than falsely offering email. ORD-PUB-ACC-003/004 and AS-07 require privacy-safe mismatch. Present the same generic localized failure panel regardless of backend rejection, no server error detail, no assertion whether order exists; real typed inputs retained. Retry remains a real submit action, not tested a second time.
- Source hierarchy heading/intro, warm surface, 64px desktop /24px mobile padding, compact left-start primary button, pale-red panel before 174×44 retry, actual own-history link and verification helper. No sample order reference or purchaser contact prefilled. Header and existing allowed history link deliberately differ from source; unsupported support contact link not invented. Actual 1440 checks responsive centering only (source 720 desktop).

## Actual browser measurements (CSS px)
|State / geometry|R29 initial|R30 initial|R30 failure|Source crop target|
|---|---|---|---|---|
|720 input x/w|32.03/655.94|64/592|64/592|64/592|
|720 first/second input y|252/348|234/340|234/340|236/340|
|720 initial CTA x/y/w/h|32/418/95.4/48|64/428/194/48|—|64/428/194/48|
|720 failure panel x/y/w/h|prior QA plain text|—|64/420/592/78|64/420/592/78|
|720 retry x/y/w/h|—|—|64/526/174/44|64/526/174/44|
|390 input x/w|24/342|24/342|24/342|24/342|
|390 first/second input y|264/360|226/328|226/328|228/328|
|390 initial CTA x/y/w/h|24/430/342/48|24/416/194/48|—|24/416/194/48|
|390 failure panel x/y/w/h|prior QA plain text|—|24/408/342/100|24/408/342/100|
|390 retry x/y/w/h|—|—|24/536/174/44|24/536/174/44|

Failure panel RGB 242/227/222; keyboard-submitted Retry retains visible focus outline rather than forced solid CTA when focused. Candidate native screenshots inspected locally. Header utility structure intentionally unchanged, empty initial inputs are dynamic state, phone not email, alternate link text retained; do not claim full-screen parity.

## Reproduction/results
`frontend/tests/commerce/order_tracking_visual_browser.py` on isolated local production-static build with QA_WEB_URL, CHROMIUM, TRACK_EVIDENCE writable local output and `--candidate` option. Pre-change baseline initial three widths, zero lookup. Candidate one ordinary obvious synthetic nonexistent lookup via keyboard, actual HTTP404; same failure resized without additional calls across 720/390/1440, retained inputs, localized generic panel above enabled Retry, focus moves back to phone with Shift+Tab, no order projection, history link preserved, no horizontal overflow, no other API mutation or page errors. Exactly one lookup, no enumeration, order/review/payment/reservation/provider/publication/outbound/email. No real successful lookup or order made; historical success not rerun. Read-only pagination browser assertion updated to new source heading (no other test semantics change).
- `npm run check` 0 errors/0 warnings.
- `npm test` 68/68.
- Live Vite production build PASS.
- Baseline/candidate actual browser PASS. Local screenshots only; SHA-256 listed below, no screenshot bytes in repo.
55199503bb181b7f0bbfc3af08a50699d2df670538d9188ed6cb871eb1e207c3  baseline/initial-1440.png
ab21680daea57f18bec8e92fbf5864af98c12f7abb935a5e74f45784f2da95ea  baseline/initial-390.png
35236ba693258fe45a7434c942f9159fec05e0d1436ef85fca23de8f76a56d5f  baseline/initial-720.png
e139a8c73b19458e2d7ba3f59f6b242fac4d978425f5f197fb5d76c1de335489  candidate/failure-1440.png
a744f863a93742067761968eb319cdbd9737122730888eeedf7e227465e4e8d2  candidate/failure-390.png
c72f6d3efc8bdea25f4b914addf30634d0e04e66b3f9f4c8466dfb5d5803bd62  candidate/failure-720.png
5d27e959df36b4b58aeaedbb6da7da20aece09eff2d37e059d55dd41a4dfed3c  candidate/initial-1440.png
5956dc91a20822d24aaa6f901aa5012ca56c0d9fbcbb252da80009ce097f837c  candidate/initial-390.png
2c1e6eda875add594a2c8dda6191bab37cf8e304ed33b45b4a0018b001ca4532  candidate/initial-720.png
