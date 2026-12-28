-- Bounded owner history with stable keyset continuation; no order data mutation.
CREATE INDEX orders_owner_history_cursor ON orders(owner_id,created_at DESC,id DESC);
