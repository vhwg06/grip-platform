-- Account-owned reusable data. Orders store independent checkout snapshots.
ALTER TABLE accounts ADD COLUMN phone text NOT NULL DEFAULT '';
CREATE TABLE delivery_addresses (
  id uuid PRIMARY KEY,
  owner_id uuid NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  label text NOT NULL CHECK (length(label) BETWEEN 1 AND 60),
  contact text NOT NULL CHECK (length(contact) BETWEEN 1 AND 120),
  address text NOT NULL CHECK (length(address) BETWEEN 1 AND 300),
  is_primary boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX delivery_owner_created ON delivery_addresses(owner_id, created_at);
CREATE UNIQUE INDEX one_primary_delivery_per_owner ON delivery_addresses(owner_id) WHERE is_primary;
