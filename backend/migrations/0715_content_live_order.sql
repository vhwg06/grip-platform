-- Public list order belongs to the live snapshot/curation, not the working draft.
-- Preserve the currently visible ordering of existing published content. This
-- is a sort key, not a reconstructed original publication timestamp.
ALTER TABLE editorial_content ADD COLUMN live_order_at timestamptz;
UPDATE editorial_content SET live_order_at=updated_at WHERE status='published';
