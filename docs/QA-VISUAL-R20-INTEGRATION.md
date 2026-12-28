# R20 targeted visual and P1 stale-readback repair — developer verification

Application parent R19 `7a6f10bc3a5ea617c6674c16b3dd775b4a81e341`; independent user-provided canonical design source unchanged: origin main `3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71`, /figma, 517 frame source inventory. No merge of user main or original assets into app candidate.

Exact four worker heads:
- order: `d825a2c745b62d6610cc4438c19968570036aff9` (3 scoped paths)
- account: `47466f4dff353f7730298699ed772fc067cfb297` (2 scoped paths)
- admin: `96f921137b1e1bb0367006487bf9d5afee571fa1` (3 scoped paths)
- content: `731f640a09aa50cdaf37ad24ce6078d2a51bb839` (2 scoped paths)

10 disjoint worker deltas; 424 required local runtime/test/spec/delta blobs verified Git SHA1, byte length/mode. No deletions, backend or migration changes: all 55 backend build inputs and both binaries byte-identical to R19/R14; prior Rust24/24 and HTTP21/21 are unchanged-backend evidence, not rerun here. Fresh final FE Svelte0 errors/0 warnings, 56/56 units, live build passed.

## Integrated actual local developer gate
- P1 Order: real customer+staff concurrent local fake COD split-group changes while earlier result open. At390/720/1440 direct “Mở đơn hàng” and “Quay lại đơn hàng” obtain both fresh endpoint projections, current target date and untouched sibling, no additional writes. Held/fault order GET, group GET and both GETs separately gate actions until retry latest state. Six checks passed. Local developer script SHA256 readback 746df9eda850eb7a2829f26213157f0414284739a774d06c95e2305374fe8b7e; direct 69d2ab16cbde556007e687d59ca461bd62e641bfb57ce6b431326c606bd4ef1f. No real provider/shipment/refund or external order actions.
- Account: actual local address modal native card/scrim/action geometry 390×600/720×560/1440×900, exact intended target, cancel/Escape/focus restoration no writes, one authorized isolated synthetic deletion only, history/default unchanged. Unchanged member role/removal UI and sole Owner/member guards 390/1440 pass.
- Admin References: six actual action labels one line contained at320/390/1440 with long enum, no overflow, parent identity unchanged. Unchanged real reusable reference Pack quantity increment/version/code and nested enum parent at390/1440 pass.
- Content Admin: actual localized offline save/publish recovery, data retention/explicit retry and readback, HTTP503 status/details, actual optimistic 409 keep changes and reload, pending/schedule order/timezone/cancel/archive and actual publish recovery 390/720/1440 passed. Historical G46 native actual author/reorder/media/product/category/private preview/publish and anonymous canonical CTA, unavailable warning/omission/recovery passed on final integration.

Artifact SHA256:
- grip-api a0101bf8500459ad7e47524429cdf396ae996583c03f4ddf1b7da2813f4da3e1
- grip-provision 044076798f0d98367cb1f8517047218fe8c916add32cb076f47aad8c61ddb959
- web aggregate e9ca01cc6b55deb8a342ab624f847c9ea0c09c0e8ed477ed91626b2826e41bff

All actual runs isolated loopback PG17/Redis8/Chromium158 with fake-data standing authorization. No real order/payment/shipment/refund/provider/contact/production, no real data, no original design assets or denied/private source uploads. Prior R18 historical warranty qualification remains separate, not retested here. Independent black-box QA remains separate; no entire SRS/Figma parity claim. Main unchanged.
