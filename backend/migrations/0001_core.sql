CREATE TABLE accounts (
 id uuid PRIMARY KEY, email text NOT NULL UNIQUE, display_name text NOT NULL,
 password_hash text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE products (
 id text PRIMARY KEY, slug text NOT NULL UNIQUE, name text NOT NULL, category text NOT NULL,
 description text NOT NULL, price_vnd bigint NOT NULL CHECK(price_vnd >= 0),
 stock int NOT NULL CHECK(stock>=0), status text NOT NULL CHECK(status IN ('draft','published','archived')),
 image text, variants jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(variants)='array')
);
CREATE TABLE saved_products (owner_id uuid NOT NULL, product_id text REFERENCES products(id), PRIMARY KEY(owner_id,product_id));
CREATE TABLE orders (
 id uuid PRIMARY KEY, code text NOT NULL UNIQUE, owner_id uuid NOT NULL, idempotency_key text,
 status text NOT NULL CHECK(status IN ('pending','confirmed','shipping','delivered','cancelled')),
 total_vnd bigint NOT NULL CHECK(total_vnd>=0), items jsonb NOT NULL CHECK(jsonb_typeof(items)='array'),
 customer_name text NOT NULL, phone text NOT NULL, delivery_address text NOT NULL, payment_method text NOT NULL CHECK(payment_method='cod'),
 note text NOT NULL DEFAULT '', created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(owner_id,idempotency_key)
);
CREATE INDEX orders_owner_created ON orders(owner_id,created_at DESC);
CREATE TABLE return_requests (
 id uuid PRIMARY KEY, order_id uuid NOT NULL UNIQUE REFERENCES orders(id),
 product_id text REFERENCES products(id), quantity int CHECK(quantity>0), reason text NOT NULL,
 status text NOT NULL DEFAULT 'requested' CHECK(status IN ('requested','approved','rejected','received')),
 created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO products (id,slug,name,category,description,price_vnd,stock,status,variants) VALUES
('moc','moc','Ghế băng Mộc','Ghế băng','Ghế băng gỗ tự nhiên.',3190000,20,'published','[{"id":"natural","label":"Gỗ tự nhiên","stock":12},{"id":"dark","label":"Gỗ tối","stock":8}]'),
('noma','noma','Ghế băng Noma','Ghế băng','Ghế băng cho không gian sống.',2480000,16,'published','[{"id":"natural","label":"Gỗ tự nhiên","stock":8},{"id":"dark","label":"Gỗ tối","stock":8}]'),
('cella','cella','Ghế băng Cella','Ghế băng','Ghế băng Cella.',3190000,10,'published','[{"id":"natural","label":"Gỗ tự nhiên","stock":5},{"id":"dark","label":"Gỗ tối","stock":5}]');
