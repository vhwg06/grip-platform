CREATE TABLE business_requests(
 id uuid PRIMARY KEY,business_id uuid NOT NULL REFERENCES businesses(id),owner_id uuid NOT NULL REFERENCES accounts(id),
 request_type text NOT NULL CHECK(request_type IN ('planning_help','order_assistance')),summary text NOT NULL,requirements text NOT NULL,
 budget_note text NOT NULL DEFAULT '',preferred_contact text NOT NULL DEFAULT '',status text NOT NULL CHECK(status IN
 ('submitted','consulting','proposal_shared','quotation_issued','revision_requested','accepted','declined','purchased')),
 created_at timestamptz NOT NULL DEFAULT now(),updated_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX biz_requests_company ON business_requests(business_id,created_at DESC);
CREATE TABLE consultations(id uuid PRIMARY KEY,request_id uuid NOT NULL REFERENCES business_requests(id),
 channel text NOT NULL CHECK(channel IN ('online','offline','async')),notes text NOT NULL,outcome text NOT NULL,scheduled_at timestamptz,operator_ref text NOT NULL,created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE proposals(id uuid PRIMARY KEY,request_id uuid NOT NULL REFERENCES business_requests(id),version int NOT NULL CHECK(version>0),
 summary text NOT NULL,notes text NOT NULL,lines jsonb NOT NULL,status text NOT NULL CHECK(status IN ('shared','superseded','accepted','declined')),
 shared_at timestamptz NOT NULL DEFAULT now(),UNIQUE(request_id,version));
CREATE TABLE proposal_revisions(id uuid PRIMARY KEY,request_id uuid NOT NULL REFERENCES business_requests(id),proposal_id uuid NOT NULL REFERENCES proposals(id),note text NOT NULL,created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE quotations(id uuid PRIMARY KEY,request_id uuid NOT NULL REFERENCES business_requests(id),proposal_id uuid NOT NULL REFERENCES proposals(id),business_id uuid NOT NULL REFERENCES businesses(id),
 lines jsonb NOT NULL,total_vnd bigint NOT NULL CHECK(total_vnd>=0),status text NOT NULL CHECK(status IN ('issued','accepted','expired','declined','superseded')),
 valid_until timestamptz,issued_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE purchase_handoffs(id uuid PRIMARY KEY,request_id uuid NOT NULL UNIQUE REFERENCES business_requests(id),business_id uuid NOT NULL REFERENCES businesses(id),
 proposal_id uuid NOT NULL REFERENCES proposals(id),quotation_id uuid NOT NULL UNIQUE REFERENCES quotations(id),accepted_by uuid NOT NULL REFERENCES accounts(id),
 order_id uuid UNIQUE REFERENCES orders(id),created_at timestamptz NOT NULL DEFAULT now());
