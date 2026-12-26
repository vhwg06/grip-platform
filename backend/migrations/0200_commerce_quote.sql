-- Seeded store configuration for local development; these are not production delivery promises.
CREATE TABLE fulfillment_services (
 id text PRIMARY KEY, zone text NOT NULL, label text NOT NULL,
 method text NOT NULL CHECK (method IN ('delivery','pickup')),
 fee_vnd bigint NOT NULL CHECK (fee_vnd>=0), capacity integer NOT NULL CHECK(capacity>0),
 min_days integer NOT NULL CHECK(min_days>=1), max_days integer NOT NULL CHECK(max_days>=min_days),
 assembly_vnd bigint CHECK(assembly_vnd>=0), active boolean NOT NULL DEFAULT true
);
INSERT INTO fulfillment_services(id,zone,label,method,fee_vnd,capacity,min_days,max_days,assembly_vnd) VALUES
 ('hcm-delivery','HCM','Giao tiêu chuẩn · TP. Hồ Chí Minh','delivery',80000,20,2,9,150000),
 ('hn-delivery','HN','Giao tiêu chuẩn · Hà Nội','delivery',90000,15,2,9,150000),
 ('hcm-pickup','HCM','Nhận tại điểm GRIP mẫu · TP. Hồ Chí Minh','pickup',0,8,1,5,NULL),
 ('hn-pickup','HN','Nhận tại điểm GRIP mẫu · Hà Nội','pickup',0,8,1,5,NULL),
 ('other-delivery','VN','Giao tiêu chuẩn · Tỉnh thành khác','delivery',150000,10,4,12,NULL);
CREATE TABLE fulfillment_slot_usage(service_id text NOT NULL REFERENCES fulfillment_services(id),slot date NOT NULL,
 used integer NOT NULL CHECK(used>=0),PRIMARY KEY(service_id,slot));
CREATE TABLE checkout_quotes (
 id uuid PRIMARY KEY,owner_id uuid NOT NULL,request jsonb NOT NULL,snapshot jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),expires_at timestamptz NOT NULL,consumed boolean NOT NULL DEFAULT false
);
CREATE INDEX checkout_quotes_owner_expiry ON checkout_quotes(owner_id,expires_at);
