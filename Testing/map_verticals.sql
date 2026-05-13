-- =============================================================
-- map_streets_vertical_patch.sql
-- Run against WAMC database in MySQL Workbench.
-- Replaces all map_streets rows with the full corrected set
-- including vertical streets.
-- =============================================================

USE WAMC;

-- Clear existing rows (safe — they're recreated below)
DELETE FROM map_streets WHERE street_id > 0;

-- ---------------------------------------------------------------
-- HORIZONTAL streets  (fixed y, band spans full district width)
-- District label renders at top of tile (~y+12px), so streets
-- start at y=18+ to leave the label clear.
-- ---------------------------------------------------------------
INSERT INTO map_streets (district_id, name, orientation, axis_value) VALUES
-- Downtown (y 0–50)
(1, 'Main St',        'horizontal', 20.0),
(1, 'King St',        'horizontal', 35.0),
-- Financial (y 0–50)
(2, 'Market St',      'horizontal', 18.0),
(2, 'Finance Ave',    'horizontal', 34.0),
-- Old Town (y 0–50)
(4, 'Heritage Rd',    'horizontal', 20.0),
(4, 'Old St',         'horizontal', 36.0),
-- Riverside (y 50–100)
(3, 'Water Rd',       'horizontal', 62.0),
(3, 'Birch St',       'horizontal', 78.0),
-- University (y 50–100)
(5, 'College Ave',    'horizontal', 64.0),
(5, 'Campus Rd',      'horizontal', 82.0),
-- Tech Park (y 50–100)
(6, 'Innovation Dr',  'horizontal', 64.0),
(6, 'Silicon Rd',     'horizontal', 82.0);

-- ---------------------------------------------------------------
-- VERTICAL streets  (fixed x, band spans full district height)
-- Positioned to leave the district-name label centred in each
-- tile column.  Column centres: Downtown/Riverside=16.5,
-- Financial/University=50, OldTown/TechPark=83.5.
-- Streets are kept away from centre so the label reads clearly.
-- ---------------------------------------------------------------
INSERT INTO map_streets (district_id, name, orientation, axis_value) VALUES
-- Downtown column (x 0–33, centre 16.5)
(1, 'Civic Ave',       'vertical',  9.0),
(1, 'Central Blvd',    'vertical', 25.0),
-- Financial column (x 33–67, centre 50)
(2, 'Exchange Blvd',   'vertical', 41.0),
(2, 'Broker Ln',       'vertical', 60.0),
-- Old Town column (x 67–100, centre 83.5)
(4, 'Cobblestone Ave', 'vertical', 75.0),
(4, 'Manor Ln',        'vertical', 93.0),
-- District-edge boundary markers (shared by adjacent tiles)
(1, 'N-S Divide',      'vertical', 33.0),
(4, 'E Divide',        'vertical', 67.0),
-- Riverside column (x 0–33, centre 16.5)
(3, 'Riverside Dr',    'vertical',  9.0),
(3, 'Quay Blvd',       'vertical', 25.0),
-- University column (x 33–67, centre 50)
(5, 'Scholar Blvd',    'vertical', 41.0),
(5, 'Library Ln',      'vertical', 60.0),
-- Tech Park column (x 67–100, centre 83.5)
(6, 'Data Blvd',       'vertical', 75.0),
(6, 'Circuit Ave',     'vertical', 93.0);

-- Verify counts
SELECT orientation, COUNT(*) AS count FROM map_streets GROUP BY orientation;