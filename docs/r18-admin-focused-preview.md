# R18 focused Catalog Admin storefront preview: developer verification

Exact R17 base `88653b7816e01016b2ddae8fd90d24cce789bd22`. Privately inspected geometry/label-corrob derived source states 744:1545, 790:94, 790:39, 792:349, 815:953, 815:1000; not original direct raster, no original bytes copied/pushed. R16 independent visual identified inline preview embedded within vast workspace (desktop doc ~5074, mobile ~7604).

- Dedicated private preview surface with separate actual shopper view and current-data panel; mobile stacked panels with compact thumbnail/title, selected choice chips. Current saved ProductModel description, fixed attributes, warranty, media and variant technical/Pack information where actually present; canonical source option IDs and exact unique matching. Explicit default only, no first/cheapest automatic selection, unavailable shows no SKU/price and shared real image fallback, no fabricated photo.
- Underlying editor stays mounted but hidden/noninteractive, preserving unsaved metadata and control state; preview uses saved server read-only projection. Close restores focus to preview trigger. Actual readiness count displayed if available, no publication action or mutation in preview. Authenticated admin scope unchanged.
- Real fixture differs in product photos, content and IDs from design example; page header/authorized nav and actual metadata retained.

Actual live R17 API binary + isolated PostgreSQL/Redis/Vite/Chromium developer test `frontend/tests/catalog-preview-r18.cjs` final exit 0:
```
PASS R18 focused private preview actual default/resolved/unavailable, saved metadata/technical/media and no implicit price/SKU, unsaved editor retained, immutable Draft/private at 390/1440 [{"width":390,"height":1831},{"width":1440,"height":1032}]
```
Browser verified distinct canonical variant SKU and prices, variant-specific vs shared image, true fixed/technical/warranty data, missing combination no implicit SKU or price, hidden editor controls, unsaved edit retained after close, exact staff record unchanged, public Draft 404, no horizontal overflow/pages errors. Svelte 0 errors/0 warnings. Developer screenshots inspected locally only. Structural improvement not actual native pixel parity or independent QA result.
