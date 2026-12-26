-- Links the openings rows that came from one purchase.
--
-- A purchase logged with several set lines becomes one openings row per set;
-- purchase_id is shared by all of them (it's the first row's id), so the app
-- and Grafana can show "came in the same bundle" and total what it cost.
-- A single-set purchase points at itself. Rows logged before this each become
-- their own purchase (see backfill_purchase_id.sql to link past multi-set
-- buys). Readers use COALESCE(purchase_id, id), so a NULL is still safe.
-- Non-destructive. Run this once against your Neon database, before deploying
-- the app code that writes it.

ALTER TABLE openings ADD COLUMN IF NOT EXISTS purchase_id INT;
UPDATE openings SET purchase_id = id WHERE purchase_id IS NULL;
CREATE INDEX IF NOT EXISTS idx_openings_purchase_id ON openings (purchase_id);
