-- Editorial media is controlled separately from canonical Catalog image storage.
CREATE TABLE editorial_media (
  id uuid PRIMARY KEY,
  mime text NOT NULL CHECK (mime IN ('image/png','image/jpeg','image/webp')),
  bytes bytea NOT NULL CHECK (octet_length(bytes) BETWEEN 16 AND 4194304),
  created_at timestamptz NOT NULL DEFAULT now()
);
