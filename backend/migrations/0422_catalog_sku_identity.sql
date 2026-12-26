-- Historical SKU spelling is kept, but no new SKU may reuse equivalent casing/spacing.
CREATE UNIQUE INDEX catalog_sku_normalized_unique ON sellable_variants(lower(trim(sku)));
