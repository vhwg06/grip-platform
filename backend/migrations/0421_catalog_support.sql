CREATE TABLE catalog_technical_definitions(
 product_id text NOT NULL REFERENCES catalog_model_schema(product_id),definition_id uuid NOT NULL REFERENCES catalog_refs(id),
 position int NOT NULL CHECK(position>=0),PRIMARY KEY(product_id,definition_id));
CREATE TABLE catalog_technical_values(
 product_id text NOT NULL,variant_id text NOT NULL,definition_id uuid NOT NULL,value jsonb NOT NULL,reference_id uuid REFERENCES catalog_refs,
 PRIMARY KEY(product_id,variant_id,definition_id),
 FOREIGN KEY(product_id,variant_id) REFERENCES catalog_variant_tuples,
 FOREIGN KEY(product_id,definition_id) REFERENCES catalog_technical_definitions);
CREATE TABLE catalog_media_versions(product_id text PRIMARY KEY REFERENCES products,revision bigint NOT NULL DEFAULT 0);
CREATE FUNCTION catalog_scope_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (SELECT count(*) FROM (
 SELECT definition_id FROM catalog_model_dimensions WHERE product_id=NEW.product_id AND definition_id=NEW.definition_id
 UNION ALL SELECT definition_id FROM catalog_fixed_values WHERE product_id=NEW.product_id AND definition_id=NEW.definition_id
 UNION ALL SELECT definition_id FROM catalog_technical_definitions WHERE product_id=NEW.product_id AND definition_id=NEW.definition_id) scope)>1
 THEN RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='ATTRIBUTE_SCOPE_CONFLICT'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER fixed_scope_guard AFTER INSERT ON catalog_fixed_values FOR EACH ROW EXECUTE FUNCTION catalog_scope_guard();
CREATE TRIGGER dimension_scope_guard AFTER INSERT ON catalog_model_dimensions FOR EACH ROW EXECUTE FUNCTION catalog_scope_guard();
CREATE TRIGGER technical_scope_guard AFTER INSERT ON catalog_technical_definitions FOR EACH ROW EXECUTE FUNCTION catalog_scope_guard();
