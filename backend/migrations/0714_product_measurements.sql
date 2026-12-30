-- Optional typed ProductModel measurement; existing rows remain unchanged.
-- Canonical length scale matches catalog_dimensions::length (1 mm = 1,000,000).
CREATE TABLE catalog_product_measurements(
 product_id text PRIMARY KEY REFERENCES products(id),
 overall_length_scaled bigint NOT NULL CHECK(overall_length_scaled>=0)
);
