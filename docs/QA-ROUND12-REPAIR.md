# R16 observed desktop Coupon Applied labels

Frozen parent R15 `afad78999a11e90a4c5f4880810786f962e6f1c3`; final tested worker `8aaed3c55053092b523d363b27ac2854a99c5f64`. Narrow 3-path scope: Checkout.svelte, existing coupon browser regression and worker report. No style/backend change. Desktop applied summary/total/continue/remove labels: “Đơn hàng”, “Tổng tạm tính”, “Tiếp tục”, “Xóa mã”, respectively. Existing keyboard actions preserved, no placement. Adjacent no-coupon/invalid/mobile states unchanged.

Integrated developer gate: 372 required runtime/test/spec/delta blobs SHA/mode verified; 55 backend inputs byte-identical to R15 and R14. R14 Rust24/24 and HTTP21/21 apply to unchanged backend; no fresh Rust/HTTP full rerun. Svelte 0 errors/0 warnings, 49/49 FE units, live production build passed. Actual production static Chromium 1440 and 390 coupon applied/invalid/remove/reprice/continue, product remove and keyboard controls passed. Compared actual integrated R15 and R16: 5 adjacent PNGs and both geometry JSON byte-identical; only applied desktop image changed. Nearby approved local synthetic CMS valid-category HTTP200 + guest browse, invalid-category HTTP422 stays private passed actual static both widths. No Figma raster bytes committed, no exact entire Figma parity claim.

SHA256 artifacts:
- grip-api a0101bf8500459ad7e47524429cdf396ae996583c03f4ddf1b7da2813f4da3e1
- grip-provision 044076798f0d98367cb1f8517047218fe8c916add32cb076f47aad8c61ddb959
- web aggregate 9468a1a579544eff02a77275cdc6b82f3628c17699900110bf9dbcd2b4980ff8

All runs isolated localhost and synthetic PG17/Redis8, Chromium158. No real order, payment, external shipment/email, public publishing or main promotion. Independent black-box QA remains separate.
