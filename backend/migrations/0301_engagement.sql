CREATE TABLE engagement_lists (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
 name text NOT NULL CHECK(length(name) BETWEEN 1 AND 80), is_default boolean NOT NULL DEFAULT false,
 share_ref uuid UNIQUE DEFAULT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX engagement_list_name ON engagement_lists(owner_id,lower(name));
CREATE UNIQUE INDEX default_list_per_owner ON engagement_lists(owner_id) WHERE is_default;
CREATE TABLE engagement_list_items (
 list_id uuid NOT NULL REFERENCES engagement_lists(id) ON DELETE CASCADE,
 product_id text NOT NULL REFERENCES products(id), variant_id text NOT NULL DEFAULT '',
 created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(list_id,product_id,variant_id)
);
CREATE TABLE product_reviews (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES accounts(id),product_id text NOT NULL REFERENCES products(id),
 order_id uuid NOT NULL REFERENCES orders(id),rating integer NOT NULL CHECK(rating BETWEEN 1 AND 5),
 title text NOT NULL CHECK(length(title)<=140),body text NOT NULL CHECK(length(body) BETWEEN 1 AND 4000),
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','published','rejected','hidden')),
 submitted_at timestamptz NOT NULL DEFAULT now(),published_at timestamptz, UNIQUE(owner_id,product_id)
);
CREATE INDEX review_public ON product_reviews(product_id,published_at DESC) WHERE state='published';
CREATE TABLE review_moderation_events (
 id bigserial PRIMARY KEY,review_id uuid NOT NULL REFERENCES product_reviews(id),
 actor_id text NOT NULL,action text NOT NULL CHECK(action IN ('approve','reject','hide')),reason text,
 prior_state text NOT NULL, new_state text NOT NULL, acted_at timestamptz NOT NULL DEFAULT now()
);
