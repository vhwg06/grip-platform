# R18 targeted Checkout residual development

Base frozen R17 `88653b7816e01016b2ddae8fd90d24cce789bd22`, independent QA `6490d6a2eed3850953ca2b005c7914a0750ffc12`. First verified scoped checkpoint `6ade3d39b34e28382fc5b4c3a5453d013f6320b3`. Source archive private; no original or actual screenshots/private IDs stored in repo. No Figma calls.

- Invalid coupon 1031:571/642 (corroborated composite crop): actual pale-red panel, specific explanatory text above input ("Mã không hợp lệ. Kiểm tra lại mã rồi thử lại."), retained entered invalid code and disabled Continue. This intentionally preserves safe disabled state rather than the source's enabled-looking dark CTA. No fake offers, no optimistic discount. Actual correction, quantity reprice, removal and next-step controls preserved.
- Mobile Review 864:5241: exact progress subline "Xác nhận lần cuối trước khi đặt.", no extra desktop subline.
- Accepted handoff 1087:21261/21335: actual purchased SKU/qty restrictions preserved. Generic editable helper replaced with explicit accepted-quotation lock guidance and genuine link back to business quotation; list/remove/quantity group described by this message. Both widths actual disabled remove/+/− and explicit drift recovery confirmed. No silent historical edit.
- Receipt source 1077:20749/20762: concise historical purchase context card shows actual persisted checkout_snapshot.business.business_name and checkout_snapshot.handoff.quotation_ref only when present. Owner-scoped existing GET /orders/:id already returns immutable snapshot; no API/DB change. Backend quotation reference is genuine UUID (fully visible/wrapping) rather than invented human number. No dependency on current membership or cart state. Existing confirmation/total/Pack/order-link preserved; full source receipt green panel visual parity not claimed.

## Actual tests

Scoped isolated exact R17 API binaries and R18 live production frontend; PostgreSQL/Redis, Chromium. `npm run check` 0 errors/0 warnings, live production build PASS, `npm test` **51/51 PASS**.

- Coupon browser 2/2 (390/1440): invalid color/message above input and retained token, continue disabled; apply valid 5%, reprice, remove, keyboard continue and real line removal.
- Buyer/payment/review browser 2/2: source mobile progress subline, desktop no extra; actual entered email recap/selected business/current fee and terms gates; no placement.
- Handoff Pack browser 2/2: quote-lock guidance association, controls disabled; actual stale Pack 4→5 blocked, explicit current handoff rebuilt, accepted quote unchanged, reack only current reviewed quote. No placement in ordinary QA invocation.
- One explicit `--place-fake-cod` isolated local synthetic invocation: at 390, actual COD placement only after canonical current Pack and explicit handoff revalidation; POST status success and exactly one additional order in owner-scoped list. Actual historical business name & quotation UUID shown on success, confirmed same persisted snapshot via GET on reload at 1440; full reference visible and exact order details link functional, no overflow or duplicate orders. No real order, shipment, payment, refund, provider, production, outbound or email. The explicit flag is loopback QA-only; routine QA visual invocation remains pre-placement.

No exact screenshot parity or broader Figma completion claimed. Independent QA to retest integrated candidate.

| Local actual evidence | SHA256 |
|---|---|
| coupon-invalid-1440.png | 3ecd56e25553722c8d9510bd86e38b4bb6bd10e7915f14a3ebba173781fbcf93 |
| coupon-invalid-390.png | 474bdd9609c71469ed2f877a13bc87967be300b688edc9de715234e48efafc8f |
| review-1440.png | 299cd26e61e1d3c14785f9c7fd8717058100f0d14905b861c7e1b6925b8dbb04 |
| review-390.png | 560b265fc4f9fd20772da4647ac48ce82ec778de3544cbe086c35ee7e1fce5b3 |
| pack-handoff-locked-390.png | 547e1e4bcb1e98a031b0b30df898525be13bba1d7480c673181c994b47367dcc |
| pack-handoff-locked-1440.png | 5d342a5aa3bacc80d782e1e948fd77d7a27d539b736e59dfe86c7c39c71b07dd |
| receipt-context-1440.png | 1aecae70660cd9094fb7a34d8373e45651a890fb8b2f66fd3533bf4aa831763a |
| receipt-context-390.png | 2f189c79d6d49e253522cf3f0657fe40c5febeb5eeb2d4a68474eb1bd5b47f2b |
