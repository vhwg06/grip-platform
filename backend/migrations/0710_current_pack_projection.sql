-- Current catalog facts follow stable reference identity; historic order/quotation JSON is untouched.
-- The stored variant columns are legacy display data / immutable selected-option guards.
CREATE VIEW catalog_current_variants AS
SELECT sv.product_id,sv.variant_id,sv.sku,
 coalesce(config.current_label,sv.label) AS label,sv.price_vnd,sv.finish,sv.size_label,
 coalesce(ref.name,dim.display_label,sv.pack) AS pack,sv.active,sv.assembly_eligible,
 CASE WHEN ref.kind='pack' THEN jsonb_build_object('reference_id',ref.id,'name',ref.name,'selling_unit',ref.selling_unit,'base_unit',ref.base_unit,'quantity',ref.quantity) ELSE NULL END AS pack_details,
 CASE WHEN ref.kind='pack' THEN ref.id ELSE NULL END AS pack_reference_id
FROM sellable_variants sv
LEFT JOIN LATERAL (
 SELECT o.reference_id,coalesce(r.name,o.label) AS display_label
 FROM catalog_tuple_values t JOIN catalog_model_dimensions md USING(product_id,definition_id)
 JOIN catalog_dimension_options o USING(product_id,definition_id,option_key)
 LEFT JOIN catalog_refs r ON r.id=o.reference_id
 WHERE (t.product_id,t.variant_id)=(sv.product_id,sv.variant_id) AND md.role='pack'
) dim ON true
LEFT JOIN LATERAL (
 SELECT f.reference_id
 FROM catalog_fixed_values f JOIN catalog_refs d ON d.id=f.definition_id
 JOIN catalog_refs r ON r.id=f.reference_id AND r.kind='pack'
 WHERE f.product_id=sv.product_id AND d.value_kind='master_reference' AND d.target_kind='pack'
 AND EXISTS(SELECT 1 FROM catalog_variant_tuples t WHERE (t.product_id,t.variant_id)=(sv.product_id,sv.variant_id))
 AND NOT EXISTS(SELECT 1 FROM catalog_model_dimensions md WHERE md.product_id=sv.product_id AND md.role='pack')
 ORDER BY d.position,d.id LIMIT 1
) fixed ON true
LEFT JOIN catalog_variant_pack_refs assigned ON (assigned.product_id,assigned.variant_id)=(sv.product_id,sv.variant_id)
LEFT JOIN catalog_refs ref ON ref.id=coalesce(assigned.pack_id,dim.reference_id,fixed.reference_id) AND ref.kind='pack'
-- A typed Pack dimension's configuration is a derived current display, not the old generated text.
LEFT JOIN LATERAL (
 SELECT string_agg(coalesce(r.name,o.label),' · ' ORDER BY md.position,md.definition_id) AS current_label
 FROM catalog_tuple_values t JOIN catalog_model_dimensions md USING(product_id,definition_id)
 JOIN catalog_dimension_options o USING(product_id,definition_id,option_key)
 LEFT JOIN catalog_refs r ON r.id=o.reference_id
 WHERE (t.product_id,t.variant_id)=(sv.product_id,sv.variant_id)
 AND EXISTS(SELECT 1 FROM catalog_model_dimensions p WHERE p.product_id=sv.product_id AND p.role='pack')
) config ON true;
CREATE OR REPLACE VIEW catalog_public_ready_variants AS
SELECT sv.* FROM catalog_current_variants sv JOIN products p ON p.id=sv.product_id
JOIN catalog_current_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id)
WHERE sv.active AND sv.price_vnd>0 AND dv.active AND dv.price_vnd>0 AND (
 (NOT EXISTS(SELECT 1 FROM catalog_model_schema s WHERE s.product_id=p.id)
  AND (sv.finish='')=(dv.finish='') AND (sv.size_label='')=(dv.size_label='') AND (sv.pack='')=(dv.pack=''))
 OR (
  EXISTS(SELECT 1 FROM catalog_typed_ready t WHERE (t.product_id,t.variant_id)=(p.id,p.default_variant_id))
  AND EXISTS(SELECT 1 FROM catalog_typed_ready t WHERE (t.product_id,t.variant_id)=(sv.product_id,sv.variant_id))
 ));
CREATE OR REPLACE VIEW catalog_projection AS SELECT p.id,p.slug,p.name,p.category,p.description,
 coalesce(dv.price_vnd,p.price_vnd) AS price_vnd,p.status,p.image,
 coalesce(sum(i.qty) FILTER(WHERE sv.active),0)::int AS stock,
 coalesce(jsonb_agg(jsonb_build_object('id',sv.variant_id,'label',sv.label,'price_vnd',sv.price_vnd,'stock',i.qty,'sku',sv.sku,
 'finish',sv.finish,'size',sv.size_label,'pack',sv.pack,'pack_details',sv.pack_details) ORDER BY sv.variant_id) FILTER(WHERE sv.active),'[]') AS variants,p.default_variant_id,p.revision
 FROM products p LEFT JOIN catalog_current_variants sv ON sv.product_id=p.id LEFT JOIN inventory i ON (i.product_id,i.variant_id)=(sv.product_id,sv.variant_id)
 LEFT JOIN sellable_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id) GROUP BY p.id,dv.price_vnd;
