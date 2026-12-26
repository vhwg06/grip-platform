-- Catalog owns configuration and SKU; inventory is a separate availability ledger.
CREATE TABLE sellable_variants(
 product_id text NOT NULL REFERENCES products(id),variant_id text NOT NULL,sku text NOT NULL UNIQUE,label text NOT NULL,
 price_vnd bigint NOT NULL CHECK (price_vnd>=0),finish text NOT NULL DEFAULT '',size_label text NOT NULL DEFAULT '',
 pack text NOT NULL DEFAULT '',active boolean NOT NULL DEFAULT true,PRIMARY KEY(product_id,variant_id)
);
CREATE TABLE inventory(product_id text NOT NULL,variant_id text NOT NULL,qty int NOT NULL CHECK(qty>=0),
 PRIMARY KEY(product_id,variant_id),FOREIGN KEY(product_id,variant_id) REFERENCES sellable_variants(product_id,variant_id));
INSERT INTO sellable_variants(product_id,variant_id,sku,label,price_vnd,finish,size_label,pack)
 SELECT p.id,v->>'id',upper(p.id||'-'||(v->>'id')),v->>'label',p.price_vnd,v->>'label','',''
 FROM products p CROSS JOIN LATERAL jsonb_array_elements(p.variants) v;
INSERT INTO inventory SELECT p.id,v->>'id',(v->>'stock')::int FROM products p CROSS JOIN LATERAL jsonb_array_elements(p.variants) v;
ALTER TABLE products DROP COLUMN stock,DROP COLUMN variants;
CREATE VIEW catalog_projection AS
 SELECT p.*,coalesce(sum(i.qty) FILTER(WHERE sv.active),0)::int AS stock,
 coalesce(jsonb_agg(jsonb_build_object('id',sv.variant_id,'label',sv.label,'price_vnd',sv.price_vnd,'stock',i.qty,'sku',sv.sku,
  'finish',sv.finish,'size',sv.size_label,'pack',sv.pack) ORDER BY sv.variant_id) FILTER(WHERE sv.active),'[]') AS variants
 FROM products p LEFT JOIN sellable_variants sv ON sv.product_id=p.id LEFT JOIN inventory i ON (i.product_id,i.variant_id)=(sv.product_id,sv.variant_id)
 GROUP BY p.id;
ALTER TABLE orders ADD COLUMN request_body jsonb, ADD COLUMN checkout_snapshot jsonb NOT NULL DEFAULT '{}';
ALTER TABLE return_requests ADD COLUMN line_id uuid;
CREATE TABLE order_events(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,order_id uuid NOT NULL REFERENCES orders(id),
 status text NOT NULL,actor text NOT NULL,created_at timestamptz NOT NULL DEFAULT now());
ALTER TABLE products ADD COLUMN default_variant_id text;
UPDATE products SET default_variant_id='natural' WHERE id IN ('moc','noma','cella');
ALTER TABLE products ADD CONSTRAINT default_variant_exists FOREIGN KEY(id,default_variant_id) REFERENCES sellable_variants(product_id,variant_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE products ADD CONSTRAINT active_has_default CHECK(status<>'published' OR default_variant_id IS NOT NULL);
-- Add field to the view without changing existing column order.
CREATE OR REPLACE VIEW catalog_projection AS SELECT p.id,p.slug,p.name,p.category,p.description,p.price_vnd,p.status,p.image,
 coalesce(sum(i.qty) FILTER(WHERE sv.active),0)::int AS stock,
 coalesce(jsonb_agg(jsonb_build_object('id',sv.variant_id,'label',sv.label,'price_vnd',sv.price_vnd,'stock',i.qty,'sku',sv.sku,
 'finish',sv.finish,'size',sv.size_label,'pack',sv.pack) ORDER BY sv.variant_id) FILTER(WHERE sv.active),'[]') AS variants,p.default_variant_id
 FROM products p LEFT JOIN sellable_variants sv ON sv.product_id=p.id LEFT JOIN inventory i ON (i.product_id,i.variant_id)=(sv.product_id,sv.variant_id) GROUP BY p.id;
ALTER TABLE return_requests DROP CONSTRAINT return_requests_order_id_key;
CREATE INDEX returns_order_line ON return_requests(order_id,line_id);
