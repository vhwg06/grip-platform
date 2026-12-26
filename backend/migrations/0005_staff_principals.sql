-- individual operator credentials are separate from customer identity.
CREATE TABLE staff_principals(
 id uuid PRIMARY KEY,email text NOT NULL UNIQUE,display_name text NOT NULL,password_hash text NOT NULL,
 role text NOT NULL CHECK(role IN ('admin','support')),active boolean NOT NULL DEFAULT true,
 revision bigint NOT NULL DEFAULT 1, auth_version bigint NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT now(),updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE staff_principal_audit(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,principal_id uuid NOT NULL REFERENCES staff_principals(id),
 actor text NOT NULL,action text NOT NULL,changes jsonb NOT NULL DEFAULT '{}',created_at timestamptz NOT NULL DEFAULT now()
);
