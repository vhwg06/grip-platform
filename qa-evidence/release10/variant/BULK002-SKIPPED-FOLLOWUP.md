# R10 BULK002 residual skipped-category follow-up

Frozen candidate 93c9d53cd81ba9113e43922ea4b4cefa4a54a074; restored runtime smoke confirmed by release coordinator. Real operator UI and ordinary HTTP, fresh isolated synthetic fixtures. No implementation/source/dev test/DB/cache/launcher read. Canonical original BDD (grip-store@924e743) Given selects one eligible and one ineligible price target; Then independently updated and failed, And per-item result includes updated, skipped and failed. Neither the original accepted scenario nor SRS §14/BR-014 defines a circumstance or predicate for skipping.

Prior exact two-row case already proves mixed valid/failed no rollback. This targeted ordinary UI probe adds the natural third case of an inactive Variant already having the requested price and repeats the same normal update. On a published product:
- Blue inactive price 120,000, Green inactive already price 0, Red active sole sale-ready default price 120,000. Select all three; set zero via actual UI.
- Blue 200, Green 200, Red 409 VARIANT_NOT_SALE_READY. UI rows: "Đã cập nhật" Blue and Green, "Thất bại" Red with semantic code. Readback Blue 0, Green 0, Red 120,000; revision 11→13.
- Repeat identical normal UI command: Blue 200, Green 200, Red 409 VARIANT_NOT_SALE_READY; same labels, same prices, revision 13→15. No skipped label/section; same-price writes classified updated even when unchanged.
- Thus updated and failed behaviors and preservation verified. No-op does not exercise skipped in actual product; not inventing a skip trigger or unsupported operator action. Canonical Given only specifies two selected items, and no specified skip predicate lets this test prove the remaining named result category.

**BULK002 remains PARTIAL**, specifically skipped result category unverified. No assertion that no-op must be skipped absent a normative predicate. Product owners/devs need to clarify/document legitimate skip condition or expose required result category; independent QA can retest actual normal supported workflow. Prior R10 25 PASS unaffected; no source changed. Actual script and JSON: bulk-skip-probe.py and bulk-skip-probe-results.json.
