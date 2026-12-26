-- Drafts are separate private records, not edits of previously shared versions.
ALTER TABLE proposals DROP CONSTRAINT proposals_status_check;
ALTER TABLE proposals ADD CONSTRAINT proposals_status_check CHECK(status IN ('draft','shared','superseded','accepted','declined'));
ALTER TABLE proposals ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
ALTER TABLE proposals ALTER COLUMN shared_at DROP NOT NULL, ALTER COLUMN shared_at DROP DEFAULT;
ALTER TABLE quotations DROP CONSTRAINT quotations_status_check;
ALTER TABLE quotations ADD CONSTRAINT quotations_status_check CHECK(status IN ('draft','issued','accepted','expired','declined','superseded'));
ALTER TABLE quotations ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
ALTER TABLE quotations ALTER COLUMN issued_at DROP NOT NULL, ALTER COLUMN issued_at DROP DEFAULT;
CREATE UNIQUE INDEX proposal_current_draft ON proposals(request_id) WHERE status='draft';
CREATE UNIQUE INDEX quotation_current_draft ON quotations(request_id) WHERE status='draft';
