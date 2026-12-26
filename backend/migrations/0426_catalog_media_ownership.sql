-- ProductImage identity has exactly one ProductModel owner, distinct from its
-- reusable asset path. Historic seed/legacy duplicates need individual IDs.
-- Preserve same-model assignments and order while rekeying only duplicate IDs.
ALTER TABLE catalog_variant_media ALTER CONSTRAINT catalog_variant_media_product_id_media_id_fkey DEFERRABLE INITIALLY DEFERRED;
DO $$
DECLARE
 d record;
 candidate text;
 nonce int;
BEGIN
 FOR d IN SELECT product_id,media_id FROM (
   SELECT product_id,media_id,row_number() OVER(PARTITION BY media_id ORDER BY product_id) AS owner_rank
   FROM catalog_product_media
 ) x WHERE owner_rank>1 ORDER BY media_id,product_id
 LOOP
   nonce:=0;
   LOOP
     candidate:='legacy-'||md5(d.product_id||chr(31)||d.media_id||chr(31)||nonce::text);
     EXIT WHEN NOT EXISTS(SELECT 1 FROM catalog_product_media WHERE media_id=candidate);
     nonce:=nonce+1;
   END LOOP;
   UPDATE catalog_variant_media SET media_id=candidate WHERE product_id=d.product_id AND media_id=d.media_id;
   UPDATE catalog_product_media SET media_id=candidate WHERE product_id=d.product_id AND media_id=d.media_id;
 END LOOP;
END $$;
SET CONSTRAINTS catalog_variant_media_product_id_media_id_fkey IMMEDIATE;
ALTER TABLE catalog_variant_media ALTER CONSTRAINT catalog_variant_media_product_id_media_id_fkey NOT DEFERRABLE;

-- Keep the owner even if the current gallery entry is removed, so an old
-- identity cannot silently migrate to another ProductModel.
CREATE TABLE catalog_product_image_owner (
 media_id text PRIMARY KEY,
 product_id text NOT NULL REFERENCES products(id),
 UNIQUE(media_id,product_id)
);
INSERT INTO catalog_product_image_owner(media_id,product_id)
 SELECT media_id,product_id FROM catalog_product_media;
ALTER TABLE catalog_product_media ADD CONSTRAINT catalog_product_image_global_id UNIQUE(media_id);
ALTER TABLE catalog_product_media ADD CONSTRAINT catalog_product_image_owner_fk FOREIGN KEY(media_id,product_id)
 REFERENCES catalog_product_image_owner(media_id,product_id);
