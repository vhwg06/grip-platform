ALTER TABLE catalog_refs ADD COLUMN unit_family text GENERATED ALWAYS AS (CASE WHEN value_kind='number' THEN 'length'::text ELSE NULL::text END) STORED;
