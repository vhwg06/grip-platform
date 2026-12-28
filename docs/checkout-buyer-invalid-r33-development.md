# R33 checkout Buyer & Delivery persistent validation

Base exact R31 `4bc1a2bd0732fd7095ddfecb7d70dcc7ec21d300`, tree `12738a8ff0720b8106121355fd460ee916d88b2a`. Isolated frontend and R31 local API/PostgreSQL/Redis fixture; no frozen edits. Independent prior R31 QA report confirmed invalid short phone 090 123 was browser-valid, missing region only native focus/error, no persistent inline error, no quote. Source tier: already-local corroborated derived native composite crops 878:7784 (1440×1180) and 878:7832 (390×1260). Not direct original, no full pixel claim or new retrieval/transfer.

## Scope
Checkout SRS §15 supported delivery destination and §34 sufficient contact for delivery/collection/order lookup; no specified street-character min or geographic text parser. Existing order lookup strips formatting and validates 7–18 ASCII digits. Existing checkout accepted digits, literal spaces and plus (max24 chars). Align frontend trimmed entry to those exact existing constraints, not a Vietnam-specific prefix rule. Existing server placement raw-text check was weaker; backend owner handles matching validation separately; no real placement attempted here.

Persistent errors on attempted Buyer form submission, re-evaluate each field on correction. Required name, actual optional-email validator, phone, nonblank delivery address (not pickup), required region, service, available slot and existing assembly consent; native validity fallback and current checkout quote/consent gates retained. Inline associated text and danger-token outlines, first invalid field focus, accessible status correction guidance. Source desktop correction title, mobile existing title, source correction subtitle and CTA only while errors remain; recovery restores normal CTA. Preserve optional recipient/note, saved address, business context, actual service/date controls and fee summary. A nonblank short address is not declared invalid solely for lacking district/city words: actual explicit region field is labeled and marked when missing. Summary totals remain dynamic; source fixture rows, exact offsets, and omitted actual controls not fabricated. No global components, shared CSS, backend/API, order or review edits.

## Actual verification
Run `python3 frontend/tests/commerce/buyer_invalid_visual_browser.py` with isolated loopback QA_WEB_URL, CHROMIUM and writable BUYER_EVIDENCE. Genuine product selection and cart read projections only. Same tests 1440×1180, 390×1260:
- 090 123 + valid synthetic name/email/nonblank short address + missing region submit remains #/checkout; phone and region explicit `aria-invalid`, associated real messages and computed danger RGB(166,61,50), first focus phone, inputs preserved; no arbitrary address min invented.
- Correct normalized phone, whitespace-only address explicitly invalid and focused after correction submit; then nonblank address clears. Region selection reveals required service error; selecting actual service reveals required schedule error; explicit first invalid focus on each attempted correction.
- Select actual available display slot, all errors clear and normal CTA enabled. Stop on corrected Buyer form **without submitting**. No checkout quote, order, payment, reservation, review or external action. Browser observer permits only ordinary read-only cart pricing, catalog-price/resolve and eligibility POST projections; no other API mutation, no page errors, no horizontal overflow. Actual service/pickup conditional implementation preserved; no placement/regression of successfully submitting a valid form claimed.
- Svelte check 0/0; FE tests 71/71 including normalized-phone edge cases; live production Vite build PASS.
- Final actual both native widths PASS. Evidence screenshots privately local; hashes below only, no original or actual screenshot bytes in GitHub.

bd09cf1d058a7b98e4918f8b892c0ea8d2c9edb9a54a5c869ad82f9249b17fec  invalid-1440.png
e83200f1230a037e7998829822348e77899f3ca25eb73357024c44d244c16af5  invalid-390.png
dd4fde8b4d8a8d35492d42e488f693d9336930ffed59376e16e56d274682d71d  recovered-1440.png
a4c72ca1820b40c026793fb053004383b3d27914249e18a4ce0bf6f5507a438d  recovered-390.png
