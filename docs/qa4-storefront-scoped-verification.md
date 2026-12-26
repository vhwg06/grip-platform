# SF06 Storefront producer-to-Cart scoped verification (R8)

This is **developer regression evidence**, not frozen independent release acceptance or a Figma parity claim. No production code changes in this storefront branch.

Pinned release7 source base: `9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd`. Static trace showed the producer/store already retained the canonical Pack: `Detail.svelte` passes `selected.pack` into `beginAdd`; `pending-add.ts` carries `ProductSelection.pack` (also on direct single-SKU add); `commerce/domain.ts` includes `pack` in its line key and CartLine. A separate read-only domain check confirmed qty 2, Pack retained, total 240,000 and immutable order line snapshot. Rendering had previously omitted this field. The Commerce/R8 integrated repairs own actual display and authoritative quote/order projection.

On 2026-12-26, the synchronized R8 Rust API, real PostgreSQL/Redis with fresh disposable local database, live Vite same-origin frontend, and real headless Chromium ran `frontend/tests/storefront-fixed-pack.cjs`. The test creates legitimate typed catalog fixtures through staff APIs (no mocked product response), including both a fixed active Pack MasterReference and a Pack dimension. It validates public DTO, exact PDP selected SKU and purchase-count helper, real pending Add handling and persisted cart line; it then validates visible canonical Pack exactly once.

| Fixture | Viewport | Actual result |
|---|---:|---|
| Finish-only Red, fixed Pack “Bộ 4 QA” | 390 | PASS, Pack stored independently of configuration, qty 2, unit 120,000, total 240,000 |
| Finish-only Red, fixed Pack “Bộ 4 QA” | 1440 | PASS, same exact variant and Pack, qty 2, total 240,000 |
| Red plus “Bộ 4 QA” Pack dimension | 390 | PASS, Pack present once in exact configuration and once in visible Cart composition (no duplicate), qty 2, total 240,000 |
| Red plus “Bộ 4 QA” Pack dimension | 1440 | PASS, same exact variant, visible Pack once, qty 2, total 240,000 |

All four cases had actual public Pack metadata, PDP “2 bộ × Bộ 4 QA”, exact variant ID and `CartLine.pack='Bộ 4 QA'`, `quantity=2` (not eight pieces), `price=120000`, one visible Pack occurrence and visible 240,000 line total. Zero page errors. Runner exited 0.

The test-only branch depends on the merged R8 Commerce rendering changes to pass; it is expected to catch the original R7 visual omission. Commerce separately tests authoritative quote/review/placement/receipt and historical quantity/Pack. The frozen release7 runtime was not modified.
