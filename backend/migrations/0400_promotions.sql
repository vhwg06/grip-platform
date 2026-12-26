-- PRO-I01–I08: never rewrite Catalog prices or historical Order amounts.
CREATE TABLE promotions (
  id uuid PRIMARY KEY, name text NOT NULL, kind text NOT NULL CHECK(kind IN ('coupon','automatic')),
  code text, effect text NOT NULL CHECK(effect IN ('percent','fixed','free_shipping')),
  value bigint NOT NULL CHECK(value>=0),
  apply_to text NOT NULL CHECK(apply_to IN ('all','products','categories')),
  target_ids jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(target_ids)='array'),
  minimum_vnd bigint NOT NULL DEFAULT 0 CHECK(minimum_vnd>=0),
  usage_limit bigint CHECK(usage_limit>0), usage_count bigint NOT NULL DEFAULT 0 CHECK(usage_count>=0),
  active boolean NOT NULL DEFAULT false, valid_from timestamptz, valid_until timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK((kind='coupon' AND code IS NOT NULL AND length(trim(code))>0 AND code=upper(trim(code))) OR
        (kind='automatic' AND code IS NULL AND usage_limit IS NULL AND effect<>'free_shipping')),
  CHECK((effect='percent' AND value BETWEEN 1 AND 100) OR (effect='fixed' AND value>0) OR (effect='free_shipping' AND value=0)),
  CHECK(valid_from IS NULL OR valid_until IS NULL OR valid_from<valid_until)
);
CREATE UNIQUE INDEX promotions_code_unique ON promotions(code) WHERE kind='coupon';
CREATE INDEX promotions_automatic ON promotions(id) WHERE kind='automatic' AND active;
CREATE TABLE order_promotions (
  order_id uuid PRIMARY KEY REFERENCES orders(id), evidence jsonb NOT NULL, captured_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE coupon_redemptions (
  order_id uuid PRIMARY KEY REFERENCES orders(id), promotion_id uuid NOT NULL REFERENCES promotions(id),
  redeemed_at timestamptz NOT NULL DEFAULT now()
);
