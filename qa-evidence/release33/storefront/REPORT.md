# R33 independent Public + Product Preview canonical Catalog regression

Exact frozen candidate `c92b00ed38fce00a33f18613f05e64d621698e65` via actual isolated standard R33 runtime, pinned spec-only BDD `test/modules/catalog/public-query/behavior.feature` and `product-preview/behavior.feature`. No inherited prior release PASS, implementation inspection, dev tests, DB/cache/launcher internals. Ordinary staff UI creates only local disposable fake reference definitions, products and typed variants with existing local media. No cart/order/review/outbound/production operations. Public resolve read-like POST only on ordinary published Catalog. Staff credentials runtime provisioned, not saved or disclosed.

## Canonical verdict: 12/12 PASS (8 Public, 4 Preview)
| ID | Actual observed |
|---|---|
| SC-GREEN-PREVIEW-001 | Private Draft grip-handle-a preview returns draft model, variants; anonymous list excludes it, detail404. |
| SC-GREEN-PREVIEW-002 | Name, fixed value QA fixed label, ordered Color Blue/Green/Red, Size 200/300mm, ordered gallery QA model/QA red variant; no stock/warehouse/inventory/order/warranty-claim state. |
| SC-GREEN-PREVIEW-003 | Explicit Red/200mm qa-red200 180000 own primary image prioritized over cheaper Blue/300mm 100000. |
| SC-GREEN-PREVIEW-004 | **Recheck** on legitimate separate draft qa-bdd-draft: explicit Red dimension and declared technical value; real staff UI saves25cm (PUT200), private preview displays250mm; return via visible Quay lại chỉnh sửa, existing expanded row retained, select cm, fill26, actual PUT200, preview renders260mm; same variant ID/dimension, technical canonical 250000000→260000000 with scale1000000, model remains Draft. |
| SC-GREEN-PUBLIC-001 | At same time real Active, Draft, Discontinued: grip-handle-a200, qa-bdd-draft404, qa-red-m404; list has only unique active ProductModel ids plus ready variants; no standalone variant ids. |
| SC-GREEN-PUBLIC-002 | **Recheck** stable slug grip-handle-a, description/category/gallery/dimensions ordered Blue/Red and 200/300mm,2 ready variants, canonical technical 250000000/scale1000000 and no operational states, Draft/Discontinued detail404. Gherkin does not require numeric value260; this fixture normal save was25cm. |
| SC-GREEN-PUBLIC-003 | Actual desktop and mobile PDP selected Red/200mm, 180000đ qa-red200 and own variant primary media, not first/cheapest Blue. |
| SC-GREEN-PUBLIC-004 | Actual second fixture red/M exact sale-ready qa-rm returns; missing, partial, unexpected, inactive Green/M and not-ready Red/L resolve no variant. |
| SC-GREEN-PUBLIC-005 | Red/200mm resolves same stable variant identity via equivalent20cm representation. |
| SC-GREEN-PUBLIC-006 | Correct compatibility excludes inactive Green, partial Red only200mm, partial200mm only Red, dimension/options preserve order. |
| SC-GREEN-PUBLIC-007 | Blue fallback model image/gallery, Red own image precedence. |
| SC-GREEN-PUBLIC-008 | Actual Active products in separate QA Handles and Ghế băng; filtered page limit1 returns one requested-category product only. |

## Raw harness clarification
cases.json retains initial PREVIEW004 and PUBLIC002 automatic FAIL statuses honestly; both superseded by explicit current successful rechecks above. Returning from preview leaves original row expanded; initial generic last-button selection was unsuitable, resulting in unchanged target technical value. Not evidence of an application save failure. New real Draft recheck uses only the already-visible row, captures actual PUT200 and observed preview canonical values, proving technical edit independence. PUBLIC002 initial harness mistakenly expects 260000000 from earlier edit; actual correct public projection value250000000 is canonical from saved25cm. Fresh current actual projection verified all clauses. No old PASS inheritance, no extra test counted. 16 raw observations include these two initial failed checks, rechecks, and supplementary mobile/technical observations. Both original canonical BDD scenario verdicts PASS by rechecks.

Evidence: cases.json, projections.json (actual initial draft-preview, public-detail, red-m-public payloads); independent QA-generated screenshot hashes:
```
11bca8450b10c316d0782e4788134bff75d5cf13d0d98d348ba9dbe646f3d69f  bdd-default-public.png
a103ae9d6afaa8cd5437e559a2621022c72ec8500984f695d5eee504e928bb6d  bdd-preview.png
a6f42cc94dcb4902a81b65ee04c37dae051a634d9f34f0ad3bea8bd37bb99154  bdd-preview004-recheck.png
2439f188b123743ce4820779c04b7ffd0c9ecc680519cf581ce4241a8cbd5461  public-mobile-default.png
```
No broad SRS/Figma completion claim; only these twelve cases.
