-- Content owns publication snapshots. Public reads never read the editable draft.
CREATE TABLE editorial_content (
  id uuid PRIMARY KEY,
  draft jsonb NOT NULL CHECK (jsonb_typeof(draft) = 'object'),
  live jsonb CHECK (live IS NULL OR jsonb_typeof(live) = 'object'),
  queued jsonb CHECK (queued IS NULL OR jsonb_typeof(queued) = 'object'),
  status text NOT NULL CHECK (status IN ('draft','published','unpublished','archived')),
  revision bigint NOT NULL DEFAULT 1 CHECK (revision > 0),
  featured_rank integer CHECK (featured_rank IS NULL OR featured_rank BETWEEN 0 AND 10000),
  publish_at timestamptz, unpublish_at timestamptz, schedule_error text,
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK ((status = 'published') = (live IS NOT NULL)),
  CHECK ((publish_at IS NULL) = (queued IS NULL)),
  CHECK (publish_at IS NULL OR unpublish_at IS NULL OR publish_at < unpublish_at)
);
CREATE UNIQUE INDEX editorial_public_slug ON editorial_content ((live->>'slug')) WHERE status='published';
CREATE INDEX editorial_publish_due ON editorial_content(publish_at) WHERE publish_at IS NOT NULL;
CREATE INDEX editorial_unpublish_due ON editorial_content(unpublish_at) WHERE unpublish_at IS NOT NULL;
-- Retain slug ownership across working, scheduled and published versions.
CREATE TABLE editorial_slugs (slug text PRIMARY KEY, content_id uuid NOT NULL REFERENCES editorial_content(id));
