-- =============================================================
-- WAMC_patch_coords.sql
-- Run this against your existing WAMC database.
-- It fixes district bounding boxes first (so the trigger passes),
-- then sets all bar map coordinates.
-- =============================================================

USE WAMC;

-- ---------------------------------------------------------------
-- STEP 1 — Drop the coordinate-validation triggers temporarily
--          so we can safely reorder the updates.
-- ---------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_bar_coords_insert;
DROP TRIGGER IF EXISTS trg_bar_coords_update;

-- ---------------------------------------------------------------
-- STEP 2 — Set correct district bounding boxes
--          3-column × 2-row seamless grid (0–100 world units)
--
--   ROW 1 (y 0–50):   Downtown | Financial | Old Town
--   ROW 2 (y 50–100): Riverside | University | Tech Park
-- ---------------------------------------------------------------
UPDATE districts SET min_x=0,   max_x=33,  min_y=0,   max_y=50  WHERE district_id=1; -- Downtown
UPDATE districts SET min_x=33,  max_x=67,  min_y=0,   max_y=50  WHERE district_id=2; -- Financial
UPDATE districts SET min_x=67,  max_x=100, min_y=0,   max_y=50  WHERE district_id=4; -- Old Town
UPDATE districts SET min_x=0,   max_x=33,  min_y=50,  max_y=100 WHERE district_id=3; -- Riverside
UPDATE districts SET min_x=33,  max_x=67,  min_y=50,  max_y=100 WHERE district_id=5; -- University
UPDATE districts SET min_x=67,  max_x=100, min_y=50,  max_y=100 WHERE district_id=6; -- Tech Park

-- ---------------------------------------------------------------
-- STEP 3 — Place each bar beside (not on) its street address.
--          Bars are offset 4–5 units from the street's y value,
--          and placed near a vertical street for a realistic look.
--
--   Street y positions (from map_verticals.sql):
--     Downtown:   Main St=20, King St=35
--     Financial:  Market St=18, Finance Ave=34
--     Old Town:   Heritage Rd=20, Old St=36
--     Riverside:  Water Rd=62, Birch St=78
--     University: College Ave=64, Campus Rd=82
--     Tech Park:  Innovation Dr=64, Silicon Rd=82
--
--   Vertical street x positions:
--     Downtown/Riverside:   Civic Ave=9,  Central Blvd=25
--     Financial/University: Exchange=41,  Broker Ln=60
--     Old Town/Tech Park:   Cobblestone=75, Manor Ln=93
--
--   Safe zones (district bounds ± 5 padding):
--     Downtown   x: 5–28   y: 5–45
--     Financial  x: 38–62  y: 5–45
--     Old Town   x: 72–95  y: 5–45
--     Riverside  x: 5–28   y: 55–95
--     University x: 38–62  y: 55–95
--     Tech Park  x: 72–95  y: 55–95
-- ---------------------------------------------------------------

-- Downtown bars — address references Main St (y=20) and King St (y=35)
-- Neon Nights: "12 Main St" → beside Civic Ave (x=9), just above Main St
UPDATE bars SET map_x=13, map_y=16 WHERE bar_id=1;
-- Pulse Club: "45 King St" → beside Central Blvd (x=25), just below King St
UPDATE bars SET map_x=21, map_y=39 WHERE bar_id=2;

-- Financial bars — Market St (y=18) and Finance Ave (y=34)
-- Sky Lounge: "88 Market St" → beside Exchange Blvd (x=41), just below Market St
UPDATE bars SET map_x=45, map_y=22 WHERE bar_id=3;
-- Elite Club: "100 Finance Ave" → beside Broker Ln (x=60), just above Finance Ave
UPDATE bars SET map_x=56, map_y=30 WHERE bar_id=4;

-- Riverside bars — Water Rd (y=62) and Birch St (y=78)
-- River Bar: "3 Water Rd" → beside Riverside Dr (x=9), just below Water Rd
UPDATE bars SET map_x=13, map_y=66 WHERE bar_id=5;
-- Panda Bar: "19 Birch Street" → beside Quay Blvd (x=25), just above Birch St
UPDATE bars SET map_x=21, map_y=74 WHERE bar_id=6;

-- Old Town bar — Old St (y=36)
-- Vintage Pub: "7 Old St" → beside Cobblestone Ave (x=75), just above Old St
UPDATE bars SET map_x=79, map_y=32 WHERE bar_id=7;

-- University bar — College Ave (y=64)
-- Campus Bar: "21 College Ave" → beside Scholar Blvd (x=41), just below College Ave
UPDATE bars SET map_x=45, map_y=68 WHERE bar_id=8;

-- Tech Park bar — Innovation Dr (y=64)
-- Tech Brew: "9 Innovation Dr" → beside Data Blvd (x=75), just below Innovation Dr
UPDATE bars SET map_x=79, map_y=68 WHERE bar_id=9;

-- ---------------------------------------------------------------
-- STEP 4 — Recreate the triggers now that bounds + coords align
-- ---------------------------------------------------------------
DELIMITER $$

DROP TRIGGER IF EXISTS trg_bar_coords_insert$$
CREATE TRIGGER trg_bar_coords_insert
BEFORE INSERT ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT; DECLARE d_max_x INT;
    DECLARE d_min_y INT; DECLARE d_max_y INT;
    DECLARE pad INT DEFAULT 5;

    SELECT min_x, max_x, min_y, max_y
      INTO d_min_x, d_max_x, d_min_y, d_max_y
      FROM districts
     WHERE district_id = NEW.district_id;

    IF d_min_x IS NOT NULL THEN
        IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
        OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Bar map_x/map_y is outside its district bounding box (5-unit padding enforced).';
        END IF;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_bar_coords_update$$
CREATE TRIGGER trg_bar_coords_update
BEFORE UPDATE ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT; DECLARE d_max_x INT;
    DECLARE d_min_y INT; DECLARE d_max_y INT;
    DECLARE pad INT DEFAULT 5;

    IF NEW.map_x <> OLD.map_x OR NEW.map_y <> OLD.map_y THEN
        SELECT min_x, max_x, min_y, max_y
          INTO d_min_x, d_max_x, d_min_y, d_max_y
          FROM districts
         WHERE district_id = NEW.district_id;

        IF d_min_x IS NOT NULL THEN
            IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
            OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Bar map_x/map_y is outside its district bounding box (5-unit padding enforced).';
            END IF;
        END IF;
    END IF;
END$$

DELIMITER ;

-- ---------------------------------------------------------------
-- Verify results
-- ---------------------------------------------------------------
SELECT b.bar_id, b.name, b.map_x, b.map_y,
       d.name AS district,
       d.min_x, d.max_x, d.min_y, d.max_y
FROM bars b
JOIN districts d ON b.district_id = d.district_id
ORDER BY b.bar_id;