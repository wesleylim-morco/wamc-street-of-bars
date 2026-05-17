-- =============================================================
-- WAMC_MAP_SEED.sql  —  Crowdedness map test seed
-- Run against an existing WAMC database (after WAMC_DB.sql
-- and WAMC_map_setup.sql).
--
-- Assigns one distinct occupancy level to each bar so every
-- colour, badge, and trend arrow can be verified in one glance.
--
-- Expected result
--   Bar          District     Occupancy  Pct  Colour  Trend
--   Neon Nights  Downtown     empty      10%  Green   ▼
--   Pulse Club   Downtown     quiet      30%  Teal    ─
--   Sky Lounge   Financial    moderate   50%  Yellow  ─
--   Elite Club   Financial    busy       70%  Orange  ─
--   River Bar    Riverside    packed     90%  Red     ▲
--   Panda Bar    Riverside    empty      10%  Green   ▼
--   Vintage Pub  Old Town     quiet      30%  Teal    ─
--   Campus Bar   University   moderate   50%  Yellow  ─
--   Tech Brew    Tech Park    busy       70%  Orange  ─
--
-- Safe to re-run: INSERT IGNORE on sensors; fresh timestamp
-- ensures new distance readings always win the MAX() query.
-- =============================================================

USE WAMC;

-- ---------------------------------------------------------------
-- STEP 1 — Register distance sensors for bars 4–9
--          Bars 1–3 already have sensors 3, 7, 11 from seed data.
--          IDs 13–18 chosen to avoid collisions.
-- ---------------------------------------------------------------
INSERT IGNORE INTO sensors (sensor_id, bar_id, sensor_type, location, registered_at, is_active) VALUES
(13, 4, 'distance', 'door', NOW(), 1),
(14, 5, 'distance', 'door', NOW(), 1),
(15, 6, 'distance', 'door', NOW(), 1),
(16, 7, 'distance', 'door', NOW(), 1),
(17, 8, 'distance', 'door', NOW(), 1),
(18, 9, 'distance', 'door', NOW(), 1);

-- ---------------------------------------------------------------
-- STEP 2 — Insert one "latest" reading per bar.
--          Timestamp 2026-05-13 22:00:00 is ahead of all
--          existing rows so it will always win the MAX() query.
-- ---------------------------------------------------------------
INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
( 3, 150.00, 'empty',    '2026-05-13 22:00:00'),
( 7, 100.00, 'quiet',    '2026-05-13 22:00:00'),
(11,  70.00, 'moderate', '2026-05-13 22:00:00'),
(13,  40.00, 'busy',     '2026-05-13 22:00:00'),
(14,  10.00, 'packed',   '2026-05-13 22:00:00'),
(15, 150.00, 'empty',    '2026-05-13 22:00:00'),
(16, 100.00, 'quiet',    '2026-05-13 22:00:00'),
(17,  70.00, 'moderate', '2026-05-13 22:00:00'),
(18,  40.00, 'busy',     '2026-05-13 22:00:00');

-- ---------------------------------------------------------------
-- STEP 3 — Verify: run this before opening the app.
--          Uses occupancy_weights to avoid repeating the CASE.
-- ---------------------------------------------------------------
SELECT
    b.bar_id,
    b.name                                      AS bar,
    d.name                                      AS district,
    COALESCE(dr.occupancy, 'no sensor')         AS occupancy,
    ow.weight                                   AS expected_pct,
    CASE dr.occupancy
        WHEN 'empty'    THEN 'Green  #10b981'
        WHEN 'quiet'    THEN 'Teal   #34d399'
        WHEN 'moderate' THEN 'Yellow #fbbf24'
        WHEN 'busy'     THEN 'Orange #fb923c'
        WHEN 'packed'   THEN 'Red    #ef4444'
    END                                         AS expected_colour,
    CASE
        WHEN ow.weight >= 80 THEN 'Red ▲'
        WHEN ow.weight <= 20 THEN 'Green ▼'
        ELSE 'Yellow ─'
    END                                         AS expected_trend,
    dr.timestamp                                AS reading_time
FROM bars b
JOIN districts d ON b.district_id = d.district_id
LEFT JOIN sensors s ON s.bar_id = b.bar_id AND s.sensor_type = 'distance'
LEFT JOIN (
    SELECT sensor_id, occupancy, timestamp
    FROM distance_readings
    WHERE (sensor_id, timestamp) IN (
        SELECT sensor_id, MAX(timestamp)
        FROM distance_readings
        GROUP BY sensor_id
    )
) dr ON dr.sensor_id = s.sensor_id
JOIN occupancy_weights ow ON ow.label = COALESCE(dr.occupancy, 'empty')
ORDER BY b.bar_id;