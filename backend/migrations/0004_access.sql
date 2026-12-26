ALTER TABLE accounts ADD COLUMN account_state text NOT NULL DEFAULT 'active' CHECK(account_state IN ('active','disabled')),
 ADD COLUMN auth_version bigint NOT NULL DEFAULT 0;
CREATE TABLE account_audit(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,account_id uuid NOT NULL REFERENCES accounts(id),
 action text NOT NULL,actor text NOT NULL,created_at timestamptz NOT NULL DEFAULT now());
