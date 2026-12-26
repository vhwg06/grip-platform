-- Purchase snapshot is immutable. Current groups and their schedule/history are separate.
CREATE TABLE order_fulfillments(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),order_id uuid NOT NULL REFERENCES orders(id),service_id text NOT NULL REFERENCES fulfillment_services(id),
 slot date NOT NULL,status text NOT NULL CHECK(status IN('preparing','ready','in_transit','completed','cancelled')),
 allocations jsonb NOT NULL CHECK(jsonb_typeof(allocations)='array'),version bigint NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX order_fulfillments_order ON order_fulfillments(order_id);
CREATE TABLE fulfillment_events(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,group_id uuid NOT NULL REFERENCES order_fulfillments(id),
 event text NOT NULL,slot date,created_at timestamptz NOT NULL DEFAULT now()
);
CREATE FUNCTION grip_open_fulfillment() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE group_id uuid; alloc jsonb;
BEGIN
 IF NEW.checkout_snapshot#>>'{fulfillment,id}' IS NULL THEN RETURN NEW; END IF;
 SELECT jsonb_agg(jsonb_build_object('line_id',x->>'line_id','quantity',(x->>'quantity')::int))
 INTO alloc FROM jsonb_array_elements(NEW.items) x;
 INSERT INTO order_fulfillments(order_id,service_id,slot,status,allocations)
 VALUES(NEW.id,NEW.checkout_snapshot#>>'{fulfillment,id}',(NEW.checkout_snapshot#>>'{fulfillment,slot}')::date,'preparing',alloc)
 RETURNING id INTO group_id;
 INSERT INTO fulfillment_events(group_id,event,slot) VALUES(group_id,'created',(NEW.checkout_snapshot#>>'{fulfillment,slot}')::date);
 RETURN NEW;
END $$;
CREATE TRIGGER grip_placed_to_fulfillment AFTER INSERT ON orders FOR EACH ROW EXECUTE FUNCTION grip_open_fulfillment();
CREATE FUNCTION grip_sync_fulfillments() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE g record; new_state text;
BEGIN
 IF OLD.status=NEW.status THEN RETURN NEW; END IF;
 FOR g IN SELECT f.*,s.method FROM order_fulfillments f JOIN fulfillment_services s ON s.id=f.service_id
    WHERE f.order_id=NEW.id AND f.status NOT IN ('completed','cancelled') FOR UPDATE OF f LOOP
   new_state:=CASE WHEN NEW.status='cancelled' THEN 'cancelled' WHEN NEW.status='delivered' THEN 'completed'
      WHEN NEW.status='shipping' AND g.method='delivery' THEN 'in_transit' ELSE g.status END;
   IF g.status<>new_state THEN
     UPDATE order_fulfillments SET status=new_state,version=version+1 WHERE id=g.id;
     INSERT INTO fulfillment_events(group_id,event,slot) VALUES(g.id,new_state,g.slot);
     IF new_state='cancelled' THEN UPDATE fulfillment_slot_usage SET used=GREATEST(used-1,0) WHERE service_id=g.service_id AND slot=g.slot;END IF;
   END IF;
 END LOOP;
 RETURN NEW;
END $$;
CREATE TRIGGER grip_order_to_groups AFTER UPDATE OF status ON orders FOR EACH ROW EXECUTE FUNCTION grip_sync_fulfillments();
CREATE TABLE support_cases(
 id uuid PRIMARY KEY,order_id uuid NOT NULL REFERENCES orders(id),line_id uuid NOT NULL,quantity int NOT NULL CHECK(quantity>0),
 intent text NOT NULL CHECK(intent IN('damaged','missing','part','quality','warranty')),
 description text NOT NULL,status text NOT NULL CHECK(status IN('submitted','in_review','closed')),
 next_step text,created_at timestamptz NOT NULL DEFAULT now(),updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX support_pending_intent ON support_cases(order_id,line_id,intent) WHERE status<>'closed';
