# R16 independent Catalog public and preview exact acceptance
Candidate ded992fde9768f2d2f95fbea86906d7ed577a2f4, tree fc6ae7299c379927413aad6090df32ab73ad9677. Current freshly isolated actual product UI and HTTP, canonical pinned Public/Preview BDD only. Ordinary local synthetic catalog fixtures via supported workflow. No source/dev tests/DB/Redis/launcher internals or external commerce/content publication. 

## Current exact cases (all PASS)
PREVIEW-001: Draft private projection, public detail 404/list excludes.
PREVIEW-002: ordered gallery, fixed attribute, typed dimension and option ordering, no forbidden operational projection.
PREVIEW-003: explicit premium default Red 200 mm SKU qa-red200, 180k, own primary image vs cheaper Blue 300mm 100k; preview doesn't pick first/lowest.
PREVIEW-004: technical value 25→26cm normalized 260000000, stable variant ID and canonical selection.
PUBLIC-001: ordinary created Active, Draft and Discontinued; only active Model IDs and sale-ready variants, no standalone variant.
PUBLIC-002: stable slug grip-handle-a; content, category, ordered gallery, dimensions/options, eligible public variants, current selling price + canonical technical value; nonactive 404; no inventory/warehouse/order/claim fields.
PUBLIC-003: actual browser initial checked Red/200mm and SKU qa-red200, premium price/own media matches explicit default not cheaper/first.
PUBLIC-004: Red/M exact qa-rm, empty, partial, unexpected, inactive Green/M and zero-price Red/L all null actual API.
PUBLIC-005: 20 cm resolves same 200 mm canonical variant.
PUBLIC-006: compatible options exclude inactive Green and incompatible values, proper Dimension/Option order.
PUBLIC-007: Red primary image overrides model, Blue fallback uses model image.
PUBLIC-008: multiple active categories, limit1 with QA Handles category gives correct exclusive result.

12/12 actual current exact PASS. No new confirmed defect. No broad SRS/Figma claim. Other SF workflows not repeated in this tightly scoped assignment. 
Actual artifacts: bdd-cases.json, draft-preview.json, public-detail.json, red-m-public.json; separate preview snapshot bdd-preview-cases.json and independent QA harness scripts. Screenshots captured locally bdd-preview.png and bdd-default-public.png, binary not archived here.
