-- Captured purchase contact only. Legacy orders are deliberately NULL;
-- never reconstruct historical contact from account/profile data.
ALTER TABLE orders ADD COLUMN customer_email text
 CHECK (customer_email IS NULL OR (length(customer_email) BETWEEN 3 AND 254 AND customer_email=btrim(customer_email)));

-- Contact is a placement snapshot, not editable by lifecycle actions.
CREATE FUNCTION preserve_order_customer_email() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.customer_email IS DISTINCT FROM OLD.customer_email THEN
  RAISE EXCEPTION 'Order customer email is immutable' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER orders_customer_email_immutable BEFORE UPDATE OF customer_email ON orders
 FOR EACH ROW EXECUTE FUNCTION preserve_order_customer_email();
