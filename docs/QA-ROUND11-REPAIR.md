# R15 scoped desktop Coupon Applied row adjustment

Frozen parent R14 `14bc230ab7f3fca270db276daf8b34639a7e3c96`; private developer worker `7ff44244b27ce8558c12af804356bb7304a59505` (4 exact paths including report, no backend changes). Integrated source and tests verified against Git SHA/mode, no deletion. Local gate: 372 required runtime/test/spec/delta blobs plus this note; all 55 backend inputs equal R14, exact binary bytes reused. No unnecessary Rust/HTTP rerun: R14's Rust24/24 and HTTP21/21 results apply to unchanged backend, not newly executed here.

Fresh R15 FE Svelte 0 errors / 0 warnings, 49/49 unit tests, live production build passed. Actual production static Chromium coupon desktop 1440 + mobile 390 both passed valid/invalid/apply/quantity repricing/remove/continue keyboard and product removal, no real order. Desktop copy and quantity x160, qty32px height, remove control x584, header64, summary408×720 and CTA220×48; no overflow. Integrated R14 and R15 local 390 coupon-applied screenshots byte-identical SHA256 cab7007395a39a640f2a9dbc6de6c3e9778122cba61d0d298fe20139cd3cb9d1, synthetic data only. Actual neighboring static CMS valid-category local synthetic publish/guest read and invalid 422/private regression passed both widths. No Figma image bytes in repository; no visual parity assertion beyond observed scoped targets.

Frozen runtime artifact SHA256:
- grip-api a0101bf8500459ad7e47524429cdf396ae996583c03f4ddf1b7da2813f4da3e1
- grip-provision 044076798f0d98367cb1f8517047218fe8c916add32cb076f47aad8c61ddb959
- web aggregate 4f847f10b97a9ba22edd10cc1b4fde50ba2d58bbe1c8954b09c7dc9db2767429

Local isolated PG17, Redis8 and Chromium158; synthetic fixture only. No payment, real production order/public publish, shipment, external email or main promotion. Separate black-box QA required.
