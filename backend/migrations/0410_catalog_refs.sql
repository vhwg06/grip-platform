-- Durable typed vocabulary; refs are deactivated instead of physically deleted.
CREATE TABLE catalog_refs (
 id uuid PRIMARY KEY, kind text NOT NULL CHECK(kind IN ('category','definition','option','material','finish','pack')),
 code text NOT NULL, name text NOT NULL, description text NOT NULL DEFAULT '', position integer NOT NULL DEFAULT 0,
 active boolean NOT NULL DEFAULT true, parent_id uuid REFERENCES catalog_refs(id), value_kind text, unit text,
 target_kind text, swatch text, selling_unit text, quantity integer, base_unit text,
 ever_used boolean NOT NULL DEFAULT false, revision bigint NOT NULL DEFAULT 1,
 CHECK(value_kind IS NULL OR value_kind IN ('text','number','boolean','enum','master_reference')),
 CHECK(kind='definition' OR (value_kind IS NULL AND unit IS NULL AND target_kind IS NULL)),
 CHECK((value_kind IS NOT DISTINCT FROM 'number')=(unit IS NOT NULL)),
 CHECK((value_kind IS NOT DISTINCT FROM 'master_reference')=(target_kind IS NOT NULL)),
 CHECK(unit IS NULL OR unit IN ('mm','cm')), CHECK(target_kind IS NULL OR target_kind IN ('material','finish','pack')),
 CHECK((kind='pack')=(quantity IS NOT NULL)), CHECK(quantity IS NULL OR quantity>0),
 CHECK((kind='pack')=(selling_unit IS NOT NULL)), CHECK((kind='pack')=(base_unit IS NOT NULL)),
 CHECK((kind='definition')=(value_kind IS NOT NULL)), CHECK(kind!='option' OR parent_id IS NOT NULL),
 CHECK(swatch IS NULL OR kind IN ('finish','option')), CHECK(kind IN ('category','option') OR parent_id IS NULL)
);
CREATE UNIQUE INDEX catalog_refs_stable_code ON catalog_refs(kind,coalesce(parent_id,'00000000-0000-0000-0000-000000000000'::uuid),lower(code));
CREATE UNIQUE INDEX catalog_master_names ON catalog_refs(kind,lower(name)) WHERE kind IN ('material','finish','pack','category');
CREATE TABLE catalog_ref_categories(product_id text PRIMARY KEY REFERENCES products(id) DEFERRABLE INITIALLY DEFERRED, category_id uuid NOT NULL REFERENCES catalog_refs(id));
CREATE TABLE catalog_fixed_values(product_id text NOT NULL REFERENCES products(id),definition_id uuid NOT NULL REFERENCES catalog_refs(id),value jsonb NOT NULL,reference_id uuid REFERENCES catalog_refs(id),PRIMARY KEY(product_id,definition_id));
INSERT INTO catalog_refs(id,kind,code,name,ever_used)
SELECT md5('grip-category:'||category)::uuid,'category','category-'||substr(md5(category),1,16),category,true FROM products GROUP BY category;
INSERT INTO catalog_ref_categories(product_id,category_id) SELECT p.id,r.id FROM products p JOIN catalog_refs r ON r.kind='category' AND r.name=p.category;
