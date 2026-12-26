-- Optional Pack metadata is separate from tuple identity. A declared Pack
-- dimension remains immutable; only non-Pack-dimensional typed variants can
-- receive a shared Pack reference through the guarded operator command.
CREATE TABLE catalog_variant_pack_refs (
 product_id text NOT NULL,variant_id text NOT NULL,pack_id uuid NOT NULL REFERENCES catalog_refs(id),
 PRIMARY KEY(product_id,variant_id),
 FOREIGN KEY(product_id,variant_id) REFERENCES catalog_variant_tuples(product_id,variant_id)
);
CREATE OR REPLACE FUNCTION catalog_preserve_typed_options() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM catalog_variant_tuples WHERE (product_id,variant_id)=(OLD.product_id,OLD.variant_id)) THEN
  IF (OLD.finish,OLD.size_label) IS DISTINCT FROM (NEW.finish,NEW.size_label)
     OR (OLD.pack IS DISTINCT FROM NEW.pack AND (
       EXISTS(SELECT 1 FROM catalog_model_dimensions WHERE product_id=OLD.product_id AND role='pack')
       OR NOT EXISTS(SELECT 1 FROM catalog_variant_pack_refs p JOIN catalog_refs r ON r.id=p.pack_id
          WHERE (p.product_id,p.variant_id)=(OLD.product_id,OLD.variant_id) AND r.kind='pack' AND r.name=NEW.pack)
     ))
  THEN RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='VARIANT_DIMENSION_LOCKED'; END IF;
 END IF;
 RETURN NEW;
END $$;
