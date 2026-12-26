ALTER TABLE products ADD COLUMN revision bigint NOT NULL DEFAULT 1 CHECK(revision>0);
CREATE OR REPLACE VIEW catalog_projection AS SELECT p.id,p.slug,p.name,p.category,p.description,
 coalesce(dv.price_vnd,p.price_vnd) AS price_vnd,p.status,p.image,
 coalesce(sum(i.qty) FILTER(WHERE sv.active),0)::int AS stock,
 coalesce(jsonb_agg(jsonb_build_object('id',sv.variant_id,'label',sv.label,'price_vnd',sv.price_vnd,'stock',i.qty,'sku',sv.sku,
 'finish',sv.finish,'size',sv.size_label,'pack',sv.pack) ORDER BY sv.variant_id) FILTER(WHERE sv.active),'[]') AS variants,p.default_variant_id,p.revision
 FROM products p LEFT JOIN sellable_variants sv ON sv.product_id=p.id LEFT JOIN inventory i ON (i.product_id,i.variant_id)=(sv.product_id,sv.variant_id)
 LEFT JOIN sellable_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id) GROUP BY p.id,dv.price_vnd;
