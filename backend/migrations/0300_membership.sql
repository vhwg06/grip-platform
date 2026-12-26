CREATE TABLE businesses (
 id uuid PRIMARY KEY, name text NOT NULL CHECK (length(name) BETWEEN 1 AND 180),
 status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','inactive')),
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE business_members (
 business_id uuid NOT NULL REFERENCES businesses(id),account_id uuid NOT NULL REFERENCES accounts(id),
 role text NOT NULL CHECK(role IN ('owner','admin','member')),status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','removed')),
 joined_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (business_id,account_id),
 CHECK (role <> 'owner' OR status='active')
);
CREATE UNIQUE INDEX one_business_owner ON business_members (business_id) WHERE role='owner' AND status='active';
CREATE INDEX membership_for_account ON business_members (account_id) WHERE status='active';
CREATE TABLE business_invitations (
 id uuid PRIMARY KEY, business_id uuid NOT NULL REFERENCES businesses(id),email text NOT NULL,
 role text NOT NULL CHECK(role IN ('admin','member')),status text NOT NULL CHECK(status IN ('pending','accepted','rejected','expired')),
 created_by uuid NOT NULL REFERENCES accounts(id),created_at timestamptz NOT NULL DEFAULT now(),expires_at timestamptz NOT NULL DEFAULT now()+interval '7 days'
);
CREATE UNIQUE INDEX one_pending_invite ON business_invitations (business_id,lower(email)) WHERE status='pending';
-- In addition to API row locking, require exactly one active owner at TX commit.
CREATE FUNCTION verify_business_owner() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE b uuid;
BEGIN
 IF TG_TABLE_NAME='businesses' THEN b:=NEW.id;
 ELSIF TG_OP='DELETE' THEN b:=OLD.business_id;
 ELSE b:=NEW.business_id; END IF;
 IF EXISTS(SELECT 1 FROM businesses WHERE id=b) AND
     (SELECT count(*) FROM business_members WHERE business_id=b AND role='owner' AND status='active')<>1 THEN
   RAISE EXCEPTION 'Business must have exactly one active owner' USING ERRCODE='23514';
 END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER enforce_business_owner AFTER INSERT ON businesses DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION verify_business_owner();
CREATE CONSTRAINT TRIGGER enforce_member_owner AFTER INSERT OR UPDATE OR DELETE ON business_members DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION verify_business_owner();
