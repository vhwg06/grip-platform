# R20 current-build independent Variant / Generation / Bulk acceptance evidence

Actual frozen candidate 948a06fa166f6db0cec0db598e9e847802c20572, tree 84a0b10635158921da9c921d6da5598718a24a3e. Exact scope **25/25 PASS**, no confirmed failure, partial, or blocked final verdict. Variant001–013 (13), Generation001–008 (8), Bulk001–004 (4); BULK005 separately owned by admin QA, not counted.

Only real isolated local browser and observed public/staff HTTP API on ordinary synthetic fixtures. No implementation, developer tests, database, Redis, launcher internals, or Figma read. No real purchase, payment, provider, shipment, production, outbound/email or actual personal data. One Hien-approved minimum local fake COD fixture for Variant013 via actual UI, single enabled final CTA click, actual receipt. No second order. No private order ID, buyer details, or raw secrets in committed evidence. Synthetic catalog IDs are necessary to demonstrate stable identity.

## Canonical specification
Exact R20 Gherkin feature files compared to R16 and byte-identical:
- Variant SHA256 cd7a61dc7ca02eb60e10ba9203ebcdfeccf15f2f8c1479efd0ee04d33158e46c
- Generation SHA256 bc7df79309293a2a94a0178faf862042d2b267cf7a88fe291f9b61eabb6ff9f1
- Bulk SHA256 3ffb2b06a72b102cb7638b9a4132ffeb4a58f10216f0953826728aba3261068e
All observed on R20, not inherited from prior passes.

## Current outcome details
Variant001–012 each PASS including variant identity/canonical values, SKU uniqueness, public options resolution, technical and media semantics; detailed per-case real readback and statuses in results JSON. Variant013 PASS: active red SKU vqa-r20-013-red, price 99000, Pack reference qty4 selling box/piece, selected red. Actual one synthetic local COD order qty1, unit price 99000. Current variant inactivated successfully; public options omit red and exact old selection resolves no active variant; SKU/price/Pack details/selected options/canonical identity unchanged in staff readback. Own historical order line before and after exactly identical (same hash), SKU reserved normalized duplicate 409. Line identifier redacted after hashing, no order ID or buyer fields.

Generation001–008 all PASS: preview not persistent; selective generation; retry existing idempotent; 101 warning with zero persisted preview; hard limit above1000 rejected; mixed batch per-row error and successful row; persist cap test 499 before request for two more rejected 422 and unchanged IDs afterward. 

Bulk001–004 all PASS: real R20 published product initially opens lifecycle summary, not edit workspace. Initial old harness selector resolved hidden inputs; not product failure. Actual displayed `Mở không gian chỉnh sửa` followed by ordinary visible row controls enables all four cases. Bulk002 mixed price update: actual updated1, skipped0, failed1 separately visible, inactive valid SKU price0 persisted, active last default guard rejected and prior price unchanged. Skipped nonempty trigger undefined; no invented nonempty claim. Bulk003 status remains protected last active variant; Bulk004 correct Pack assignment and inactive/wrong-kind rejection unchanged persistence.

## Durable checkpoints
- variant001-012-results.json commit 7781c3995c275cc297ce89bc0d4b11ebf177093f.
- generation001-008-results.json commit cc4ea963ea7057d53cdcd33f3ec5ad8211f50646.
- bulk001-004-results.json commit f95b2f7f86efcf37e4ca65553608e792486b08c9.
- variant013-history-results.json commit ae27e4015abcf70f7666c14ac1e0ecef19df16dd.

Harness provenance: previous independent R16 variant QA branch 560b42618e9c91f88b65475db05a622c9d92374f (batch/generation/bulk); R17 exact history branch 583d20a840924fd2902e7570412c7255c3935276. Candidate fixture namespace r16/r17→r20. Exclude old 013 partial function call, separate actual history harness. Bulk navigate then click visible Mở không gian chỉnh sửa, wait Các phiên bản; map visible SKU row to checkbox via ordinary accessible UI, label click only if actual visible label. No forced action.

Actual executed QA script SHA256:
- batch.py 6fc8b018614d0705c521978352a711c2438b8234023232a81e7c919e78791cda
- generation.py 0d11e0e17c9dffa73e32ef2c35860941099ce40851b4fd79b51b156f5f642b9b
- bulk.py 7303b883db79c2b385e7b5def84f7dc9fb93833e69757bc5a8daf5c8b14ead40
- variant013.py 349db3bf5f1ab0514849abc6be0d1b20bd40d90ebc9ff4c20313ed29ca5d6252

No full-product/SRS/Figma acceptance claimed; exact 25 assigned canonical scenarios only.
