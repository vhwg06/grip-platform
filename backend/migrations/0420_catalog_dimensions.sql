-- Explicit per-model typed schema. Absence means legacy display columns remain the authority.
-- No inference or conversion of existing finish/size/pack labels to typed master-data IDs.
CREATE TABLE catalog_model_schema(product_id text PRIMARY KEY REFERENCES products(id),revision bigint NOT NULL DEFAULT 1);
CREATE TABLE catalog_model_dimensions(
 product_id text NOT NULL REFERENCES catalog_model_schema(product_id),definition_id uuid NOT NULL REFERENCES catalog_refs(id),
 role text NOT NULL CHECK(role IN ('finish','size','pack','other')),position integer NOT NULL CHECK(position>=0),
 PRIMARY KEY(product_id,definition_id));
CREATE UNIQUE INDEX catalog_semantic_group_once ON catalog_model_dimensions(product_id,role) WHERE role<>'other';
CREATE TABLE catalog_dimension_options(
 product_id text NOT NULL,definition_id uuid NOT NULL,option_key text NOT NULL,source_value jsonb NOT NULL,
 label text NOT NULL,reference_id uuid REFERENCES catalog_refs(id),position integer NOT NULL CHECK(position>=0),
 PRIMARY KEY(product_id,definition_id,option_key),FOREIGN KEY(product_id,definition_id) REFERENCES catalog_model_dimensions);
CREATE TABLE catalog_variant_tuples(
 product_id text NOT NULL,variant_id text NOT NULL,canonical text NOT NULL,
 PRIMARY KEY(product_id,variant_id),UNIQUE(product_id,canonical),
 FOREIGN KEY(product_id,variant_id) REFERENCES sellable_variants);
CREATE TABLE catalog_tuple_values(
 product_id text NOT NULL,variant_id text NOT NULL,definition_id uuid NOT NULL,option_key text NOT NULL,
 PRIMARY KEY(product_id,variant_id,definition_id),FOREIGN KEY(product_id,variant_id) REFERENCES catalog_variant_tuples,
 FOREIGN KEY(product_id,definition_id,option_key) REFERENCES catalog_dimension_options);
CREATE VIEW catalog_typed_ready AS
 SELECT t.product_id,t.variant_id FROM catalog_variant_tuples t WHERE
 NOT EXISTS(SELECT 1 FROM catalog_model_dimensions md WHERE md.product_id=t.product_id AND NOT EXISTS
  (SELECT 1 FROM catalog_tuple_values tv WHERE (tv.product_id,tv.variant_id,tv.definition_id)=(t.product_id,t.variant_id,md.definition_id)));
-- Read compatibility: history remains readable if a reference is retired, but cannot be newly assigned.
CREATE VIEW catalog_public_ready_variants AS
SELECT sv.* FROM sellable_variants sv JOIN products p ON p.id=sv.product_id
JOIN sellable_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id)
WHERE sv.active AND sv.price_vnd>0 AND dv.active AND dv.price_vnd>0 AND (
 (NOT EXISTS(SELECT 1 FROM catalog_model_schema s WHERE s.product_id=p.id)
  AND (sv.finish='')=(dv.finish='') AND (sv.size_label='')=(dv.size_label='') AND (sv.pack='')=(dv.pack=''))
 OR (
  EXISTS(SELECT 1 FROM catalog_typed_ready t WHERE (t.product_id,t.variant_id)=(p.id,p.default_variant_id))
  AND EXISTS(SELECT 1 FROM catalog_typed_ready t WHERE (t.product_id,t.variant_id)=(sv.product_id,sv.variant_id))
 ));
-- A generic legacy edit cannot attach a made-up SKU to a typed model, rewrite semantic selections,
-- or leave a published default unready. Defer final checks until legitimate multi-step writes settle.
CREATE FUNCTION catalog_check_typed_variant() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM catalog_model_schema WHERE product_id=NEW.product_id) THEN
  IF NOT EXISTS(SELECT 1 FROM catalog_typed_ready WHERE product_id=NEW.product_id AND variant_id=NEW.variant_id)
   THEN RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='MISSING_DIMENSION_VALUE'; END IF;
  IF EXISTS(SELECT 1 FROM products p WHERE p.id=NEW.product_id AND p.status='published'
    AND NOT EXISTS(SELECT 1 FROM catalog_public_ready_variants rv WHERE (rv.product_id,rv.variant_id)=(p.id,p.default_variant_id)))
   THEN RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='DEFAULT_VARIANT_NOT_SALE_READY'; END IF;
 END IF; RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER typed_variant_guard AFTER INSERT OR UPDATE ON sellable_variants DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION catalog_check_typed_variant();
CREATE FUNCTION catalog_preserve_typed_options() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN IF (OLD.finish,OLD.size_label,OLD.pack) IS DISTINCT FROM (NEW.finish,NEW.size_label,NEW.pack)
 AND EXISTS(SELECT 1 FROM catalog_variant_tuples WHERE (product_id,variant_id)=(OLD.product_id,OLD.variant_id))
 THEN RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='VARIANT_DIMENSION_LOCKED'; END IF; RETURN NEW; END $$;
CREATE TRIGGER typed_identity_guard BEFORE UPDATE ON sellable_variants FOR EACH ROW EXECUTE FUNCTION catalog_preserve_typed_options();
