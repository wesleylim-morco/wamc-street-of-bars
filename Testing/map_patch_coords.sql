-- =============================================================
-- WAMC_patch_coords.sql
-- Run this against existing WAMC database.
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
-- STEP 3 — Place each bar inside its district's safe zone
--          (district bounds ± 5-unit padding = safe zone)
--
--   Downtown   safe x: 5–28   safe y: 5–45
--   Financial  safe x: 38–62  safe y: 5–45
--   Old Town   safe x: 72–95  safe y: 5–45
--   Riverside  safe x: 5–28   safe y: 55–95
--   University safe x: 38–62  safe y: 55–95
--   Tech Park  safe x: 72–95  safe y: 55–95
-- ---------------------------------------------------------------
UPDATE bars SET map_x=12, map_y=20 WHERE bar_id=1; -- Neon Nights  (Downtown)
UPDATE bars SET map_x=24, map_y=35 WHERE bar_id=2; -- Pulse Club   (Downtown)
UPDATE bars SET map_x=44, map_y=18 WHERE bar_id=3; -- Sky Lounge   (Financial)
UPDATE bars SET map_x=58, map_y=38 WHERE bar_id=4; -- Elite Club   (Financial)
UPDATE bars SET map_x=10, map_y=62 WHERE bar_id=5; -- River Bar    (Riverside)
UPDATE bars SET map_x=25, map_y=80 WHERE bar_id=6; -- Panda Bar    (Riverside)
UPDATE bars SET map_x=82, map_y=25 WHERE bar_id=7; -- Vintage Pub  (Old Town)
UPDATE bars SET map_x=50, map_y=70 WHERE bar_id=8; -- Campus Bar   (University)
UPDATE bars SET map_x=82, map_y=75 WHERE bar_id=9; -- Tech Brew    (Tech Park)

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