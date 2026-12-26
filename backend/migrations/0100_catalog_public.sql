-- Ordered media belongs to a product. A composite FK keeps variant assignments inside it.
CREATE TABLE catalog_product_media (
 product_id text NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 media_id text NOT NULL, path text NOT NULL CHECK(path LIKE '/%' AND path NOT LIKE '//%' AND position('/../' in path)=0 AND position(chr(92) in path)=0),
 alt text NOT NULL DEFAULT '', position int NOT NULL CHECK(position>=0), primary_image boolean NOT NULL DEFAULT false,
 PRIMARY KEY(product_id,media_id), UNIQUE(product_id,position)
);
CREATE UNIQUE INDEX catalog_one_primary_image ON catalog_product_media(product_id) WHERE primary_image;
CREATE TABLE catalog_variant_media (
 product_id text NOT NULL, variant_id text NOT NULL,media_id text NOT NULL,position int NOT NULL CHECK(position>=0),
 primary_image boolean NOT NULL DEFAULT false,PRIMARY KEY(product_id,variant_id,media_id),UNIQUE(product_id,variant_id,position),
 FOREIGN KEY(product_id,variant_id) REFERENCES sellable_variants(product_id,variant_id) ON DELETE CASCADE,
 FOREIGN KEY(product_id,media_id) REFERENCES catalog_product_media(product_id,media_id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX catalog_one_variant_primary ON catalog_variant_media(product_id,variant_id) WHERE primary_image;
CREATE TABLE catalog_product_information (
 product_id text NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 section_key text NOT NULL, title text NOT NULL, summary text NOT NULL, body text NOT NULL DEFAULT '',
 position int NOT NULL CHECK(position>=0), PRIMARY KEY(product_id,section_key), UNIQUE(product_id,position)
);
CREATE TABLE catalog_recommendations (
 product_id text NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 related_id text NOT NULL REFERENCES products(id) ON DELETE CASCADE, reason text NOT NULL CHECK(length(trim(reason))>0),
 position int NOT NULL CHECK(position>=0),CHECK(product_id<>related_id),PRIMARY KEY(product_id,related_id),UNIQUE(product_id,position)
);
-- Figma examples only: use the three actual authorized images/identities without inventing gallery views.
INSERT INTO catalog_product_media(product_id,media_id,path,alt,position,primary_image) VALUES
 ('moc','front','/assets/storefront/21a9cbcb40e42432.webp','Ghế băng Mộc bọc vải Sage, chân gỗ',0,true),
 ('noma','front','/assets/storefront/21a9cbcb40e42432.webp','Ghế băng Noma bọc vải dệt',0,true),
 ('cella','front','/assets/storefront/d17bb3947f042c85.webp','Ghế băng Cella bọc vải tối màu',0,true);
INSERT INTO catalog_product_information VALUES
 ('moc','material','Chất liệu và hoàn thiện','Sage · chân gỗ','',0),
 ('noma','material','Chất liệu và hoàn thiện','Vải dệt · bề mặt mờ','',0),
 ('cella','material','Chất liệu và hoàn thiện','Vải dệt · chân gỗ','',0);
INSERT INTO catalog_recommendations VALUES
 ('moc','noma','Cùng chất liệu vải dệt để so sánh.',0),('moc','cella','Cùng chất liệu vải dệt để so sánh.',1),
 ('noma','cella','Cùng chất liệu vải dệt để so sánh.',0),('cella','noma','Cùng chất liệu vải dệt để so sánh.',0);
-- Queryable display facets are a projection; they do not define variant identity or stock.
CREATE TABLE catalog_material_facets(product_id text NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  label text NOT NULL, PRIMARY KEY(product_id,label));
INSERT INTO catalog_material_facets VALUES('moc','Gỗ'),('moc','Vải dệt'),('noma','Vải dệt'),('cella','Gỗ'),('cella','Vải dệt');
