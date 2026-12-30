-- Local service/product configuration; new sellable variants are not automatically assembly eligible.
ALTER TABLE sellable_variants ADD COLUMN assembly_eligible boolean NOT NULL DEFAULT false;
UPDATE sellable_variants SET assembly_eligible=true WHERE product_id IN ('moc','noma','cella');
ALTER TABLE fulfillment_services ADD COLUMN venue text;
UPDATE fulfillment_services SET venue=label WHERE method='pickup';
ALTER TABLE fulfillment_services ADD CONSTRAINT pickup_has_venue CHECK(method<>'pickup' OR venue IS NOT NULL);
