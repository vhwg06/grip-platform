# VIS-R9-01 developer responsive verification (R10)

Frozen R9 base `f3d56fe12b33ee1894b72a0c5526f2099f9f7a05`. Independent R9 reported a two-row bulk-media UI overflow at canonical 390px (document scrollWidth 419) and clipped fieldsets. This is the developer repair and scoped runtime evidence, not independent QA.

## Repair

- Scoped bulk-media fieldsets and legends can shrink and wrap long SKU/image labels.
- Grouped image checkboxes retain their visible named labels and native controls; order buttons move below labels at narrow widths rather than clipping.
- Mobile admin workspace grid permits its content to shrink; no overflow masking or hidden functional controls.
- Same per-variant assignment, primary and ordering behavior; no backend edits.

## Actual live browser regression

Developer normal staff fixture creates two variants with SKU lengths >80, adds two named ProductImage entities, selects both Variants and opens both per-row overrides with both images selected. Before repair on R9 binary/R10 baseline UI, the stress fixture reproduced document width 723 versus viewport 390; both fieldsets clipped. After repair on synchronized R10 Rust binary + actual PostgreSQL/Redis + Vite/Chromium, `frontend/tests/admin-bulk-media-responsive.cjs` exited 0:

| viewport | document scrollWidth | controls and four named image options |
|---:|---:|---|
| 390 | 390 | fully in bounds, Tab reachable |
| 320 (supplemental) | 320 | fully in bounds, Tab reachable |
| 768 | 768 | fully in bounds, Tab reachable |
| 1440 | 1440 | fully in bounds, Tab reachable |

The test checks both fieldsets, each input/select/button bounds, unique per-row input and primary/order control counts, actual keyboard Tab reachability, and real single batch POST followed by staff gallery GET to verify independent persisted order/primary for both variants. No page errors. Svelte diagnostics 0 errors/0 warnings.

Independent R10 visual/functional retest remains required. No Figma exports compared and no 100% design-fidelity claim.
