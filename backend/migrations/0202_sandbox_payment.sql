-- Local QA tender. This table is not a payment gateway or collection of card details.
ALTER TABLE orders DROP CONSTRAINT orders_payment_method_check;
ALTER TABLE orders ADD CONSTRAINT orders_payment_method_check CHECK(payment_method IN ('cod','sandbox'));
CREATE TABLE sandbox_payment_attempts(
 id uuid PRIMARY KEY,quote_id uuid NOT NULL,owner_id uuid NOT NULL,
 amount_vnd bigint NOT NULL CHECK(amount_vnd>=0),status text NOT NULL CHECK(status IN ('authorized','declined','consumed')),
 expires_at timestamptz NOT NULL,created_at timestamptz NOT NULL DEFAULT now(),
 order_id uuid UNIQUE REFERENCES orders(id),CHECK((status='consumed')=(order_id IS NOT NULL))
);
CREATE INDEX sandbox_payment_quote_owner ON sandbox_payment_attempts(quote_id,owner_id);
