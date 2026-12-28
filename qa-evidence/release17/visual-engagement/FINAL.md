# R17 independent Engagement actual visual/behavior retest

Frozen R17 88653b7816e01016b2ddae8fd90d24cce789bd22, actual disposable loopback QA only; prior R16 strict direct native user source 14 frame IDs and hashes retained in R16 metadata. Actual Chromium normal state transitions on seeded synthetic customers/products. No implementation/dev tests/DB/cache/launcher inspection, no Figma call, no external share/payment/shipment. Original rasters viewed privately, not uploaded. Actual hash and rendered text/geometry evidence in JSON commits. No exact pixel parity claim.

## All 14 direct frames now actually compared

| Source node | Native CSS geometry observed | Actual scoped visual result |
|---|---:|---|
|1005:10589 listing signed out desktop|320×220|Compact warm dialog in Browse, correct state label/action/footer; restored.|
|1005:10596 listing return desktop|320×220|Actual canonical /catalog auth return, paired saved/change-list controls and message; restored.|
|1015:11293 listing failure desktop|320×220|Actual browser offline first save, failure dialog/retry, stays on product.|
|1005:10603 listing signed out mobile|342×144|Compact correct mobile title/CTA/footer.|
|1005:10609 listing return mobile|342×144|Canonical /catalog return dialog with both controls and default-list message.|
|1015:11294 listing failure mobile|342×180|Actual offline failure and retry.|
|1005:10615 PDP signed out desktop|320×230|Correct contextual panel rather than old direct generic login navigation.|
|1005:10622 PDP return desktop|320×230|Correct title, paired controls, green saved status; returns product.|
|1015:11295 PDP failure desktop|320×230|Actual offline failure/retry.|
|1005:10629 PDP signed out mobile|350×144|Correct compact panel.|
|1005:10635 PDP return mobile|350×144|Correct selected product return and status.|
|1015:11296 PDP failure mobile|350×180|Actual offline failure/retry.|
|1001:9456 Saved hub desktop|1440×980|Two image cards (Mộc/Noma), sidebar x48/w320, content x448, correct top CTA/header/list labels and photo layout restored.|
|1001:9457 Saved hub mobile|390×1120|Stacked list cards, top-right create CTA, image preview and remaining-product action restored.|

All panel CSS boxes exactly native widths/heights. Desktop floating listing panel raster crops sometimes 1px extra because subpixel screenshot rounding (CSS box exact), not pure same-size pixel metrics. Viewed crops render matching titles, statuses, CTA placements/background hierarchy with remaining font/line-position/color rendering differences (e.g. mobile failure button ~8px higher than source). Same-size raw exact RGB fractions for matched signed-out/return crops ~83.7–88.1%; failure backgrounds near but not exact RGB, so ~5% exact, MAE ~9–16.2/255. Hub raw MAE 6.799/11.765 and same-size exact RGB 88.31/81.97%; actual fixture counts 2/0/0 vs original 8/5/3 and actual Catalog image assets differ, intentionally not faked. Not a pixel-perfect judgment from raw metrics or data differences. Structural R16 ENG-VIS-01/02/03 substantially repaired, actual direct all 14 now reached; offline failures were not fabricated (real controlled browser offline).

## New confirmed S2 current R17 functional defect: bare landing Save auth origin

**ENG-SAV-001** requires contextual sign-in, return to origin, complete save; expressly no Account Overview routing. Actual ordinary bare `/` renders Browse at both widths. Product-card Save opens proper native dialog, but its actual CTA navigates `/#/account/sign-in?returnTo=%2Faccount`; valid synthetic login ends `/#/account`, no return-origin Save dialog. Own Saved hub contains Mộc, so save intent persisted but route/message fails. Reproduced 1440 and 390. Contrast ordinary actual `/#/catalog` correct `returnTo=%2Fcatalog`, returns same route and native status panel both widths; PDP `/#/products/noma` returns same product with selected dark variant (mobile exact NOMA-DARK before/after; desktop saved item shows Gỗ tối). This is an actual R17 FAIL, routed to coordinator; R18 fix pending. No source changed by QA.

Keyboard: Save focused then Enter opened labelled dialog, dialog receives focus, Tab reaches actual Đăng nhập để lưu CTA at both surfaces/widths. Dialog accessible role/labels captured. No broad keyboard-trap claim.

All four offline fail/retry scenarios verified: visible native failure panel, reconnected before retry and separate own list read unchanged, single ordinary Retry saves intended item. Initial mobile listing retry looked absent in one-item compact hub; targeted full list management read proves before/failure same Mộc only, after one retry Mộc+Noma exactly, success feedback. No fake data or persistence state. Evidence mobile-retry-full-detail.json.

## Named lists and own sandbox recipient share/revoke

Actual named lists Phòng khách/Bàn làm việc created via ordinary UI; two default saved models visible. Share default enabled only inside isolated loopback: recipient independent synthetic account sees actual read-only Mộc/Noma, no edit/remove control, explicitly copies to named QA recipient copy (2 items). Owner revoked actual generated test link; old link says not found/revoked, 0 items; owner retains original 2. Recipient own hub QA recipient copy still 2 after revocation; individual copied-list two-item content was not separately reopened in this run, so qualified independent membership count rather than strict per-item persistence claim. No link tokens/private IDs committed; no outbound transmission. No other direct compare/review source frames assigned, no review purchase.

## Separate exact Catalog historical case

**SC-GREEN-VARIANT-013 R17 PASS** under explicit user project-scoped local fake COD approval. One successful actual sandbox COD order only (first prior R11 button locator stopped before final submission; corrected current actual Payment Xem lại đơn hàng and Review Đặt hàng). One click on actual enabled Review action, accepted own synthetic order. Order line red SKU, exact Pack details/reference, qty1, purchase unit99000 identical before/after variant inactivation. Admin selected/commercial fields unchanged, public option disappears, resolve becomes null, normalized duplicated SKU on other model rejected 409. No payment/shipment/refund or external action. Evidence variant013-current-results.json.

Evidence: auth-panel-results.json, listing-return-results.json, offline-results.json, mobile-retry-full-detail.json, hub-results.json, local-share-revoke-results.json, variant013-current-results.json. Source originals not archived; metrics and node IDs only. Current visual restoration and scoped behavior as above, **one confirmed S2 root-route failure remains in R17**, no universal 100% claim.
