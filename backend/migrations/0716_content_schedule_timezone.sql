-- The scheduled absolute instants remain authoritative. Retain the author's
-- timezone for display/editing metadata; old schedules have unknown zones.
ALTER TABLE editorial_content ADD COLUMN schedule_timezone text;
