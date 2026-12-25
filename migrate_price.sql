-- Adds what you paid to each pack opening.
--
-- price is this row's share of the purchase, in dollars. A purchase logged
-- with several set lines has its total split across them by pack count (to
-- the cent, so the shares add back up to what was paid), which keeps per-set,
-- per-store and per-product cost a plain SUM(price) / SUM(quantity).
-- NULL means no price was entered: rows logged before this, or left blank.
-- Non-destructive. Run this once against your Neon database, before deploying
-- the app code that writes it.

ALTER TABLE openings ADD COLUMN IF NOT EXISTS price NUMERIC(8, 2)
    CHECK (price >= 0);
