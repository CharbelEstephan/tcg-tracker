-- Optional: link past rows that look like one purchase. Run after
-- migrate_purchase_id.sql.
--
-- Before multi-set logging, or when a multi-set submit was used, a purchase
-- shows up as consecutive ids with the same date, product, store, opener and
-- notes but different sets. Each group below was found that way on
-- 2026-12-26; every row in a group gets the group's first id.

UPDATE openings SET purchase_id = g.first_id
FROM (VALUES
    (10, ARRAY[10, 11]),          -- 2026-08-01 Prize Nexus Night, Dreamers Vault
    (12, ARRAY[12, 13]),          -- 2026-08-03 Single Packs, Level Up - St.Paul
    (39, ARRAY[39, 40]),          -- 2026-09-02 Prize Nexus Night, Solz
    (49, ARRAY[49, 50]),          -- 2026-10-17 Single Packs, TCG Dojo
    (70, ARRAY[70, 71]),          -- 2026-11-08 Single Packs, Level Up - St.Paul
    (76, ARRAY[76, 77]),          -- 2026-11-27 Single Packs, Gamer's Library
    (80, ARRAY[80, 81]),          -- 2026-11-29 Single Packs, Level Up - St.Paul
    (84, ARRAY[84, 85, 86]),      -- 2026-12-02 Single Packs, TCG Dojo
    (87, ARRAY[87, 88, 89]),      -- 2026-12-04 Single Packs, Table Top Tournaments
    (92, ARRAY[92, 93]),          -- 2026-12-05 Prize Nexus Night, Dreamers Vault
    (96, ARRAY[96, 97]),          -- 2026-12-10 Single Packs, TCG Dojo
    (99, ARRAY[99, 100, 101]),    -- 2026-12-12 Single Packs, Play or Draw - Glendale
    (103, ARRAY[103, 104, 105, 106, 107])  -- 2026-12-17 Gift of the Rift, Distro
) AS g(first_id, ids)
WHERE openings.id = ANY(g.ids);
