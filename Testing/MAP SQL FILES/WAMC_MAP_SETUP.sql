-- =============================================================
-- WAMC_map_setup.sql  —  Map feature setup
-- Run this AFTER WAMC_DB.sql.
-- Sets up everything needed by the Crowdedness Map view:
--   1. map_streets table + street data
--   2. Coordinate-validation triggers on bars
-- Bar coordinates are already set correctly in WAMC_DB.sql;
-- this file re-applies them after the triggers are in place
-- so future inserts/updates are validated automatically.
-- =============================================================

USE WAMC;

-- =============================================================
-- 1. MAP STREETS
--    Each row defines one street band in a district.
--    orientation = 'horizontal' → fixed y (axis_value), band spans district width
--    orientation = 'vertical'   → fixed x (axis_value), band spans district height
-- =============================================================

CREATE TABLE IF NOT EXISTS map_streets (
    street_id   INT AUTO_INCREMENT PRIMARY KEY,
    district_id INT          NOT NULL,
    name        VARCHAR(100) NOT NULL,
    orientation ENUM('horizontal','vertical') NOT NULL DEFAULT 'horizontal',
    axis_value  DECIMAL(5,2) NOT NULL,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

-- Clear before inserting so this file is safely re-runnable
DELETE FROM map_streets WHERE street_id > 0;

INSERT INTO map_streets (district_id, name, orientation, axis_value) VALUES
-- ── Horizontal streets (fixed y) ──────────────────────────────────────────
-- District 1 – Downtown      (y 0–50; label renders ~y+12px, streets start at y=16+)
(1, 'Main St',         'horizontal', 20.0),
(1, 'King St',         'horizontal', 35.0),
-- District 2 – Financial     (y 0–50)
(2, 'Market St',       'horizontal', 18.0),
(2, 'Finance Ave',     'horizontal', 34.0),
-- District 4 – Old Town      (y 0–50)
(4, 'Heritage Rd',     'horizontal', 20.0),
(4, 'Old St',          'horizontal', 36.0),
-- District 3 – Riverside     (y 50–100)
(3, 'Water Rd',        'horizontal', 62.0),
(3, 'Birch St',        'horizontal', 78.0),
-- District 5 – University    (y 50–100)
(5, 'College Ave',     'horizontal', 64.0),
(5, 'Campus Rd',       'horizontal', 82.0),
-- District 6 – Tech Park     (y 50–100)
(6, 'Innovation Dr',   'horizontal', 64.0),
(6, 'Silicon Rd',      'horizontal', 82.0),

-- ── Vertical streets (fixed x) ────────────────────────────────────────────
-- District 1 – Downtown      (x 0–33; centre ≈ 16.5)
(1, 'Civic Ave',       'vertical',  9.0),
(1, 'Central Blvd',    'vertical', 25.0),
-- District 2 – Financial     (x 33–67; centre = 50)
(2, 'Exchange Blvd',   'vertical', 41.0),
(2, 'Broker Ln',       'vertical', 60.0),
-- District 4 – Old Town      (x 67–100; centre ≈ 83.5)
(4, 'Cobblestone Ave', 'vertical', 75.0),
(4, 'Manor Ln',        'vertical', 93.0),
-- District 3 – Riverside     (x 0–33)
(3, 'Riverside Dr',    'vertical',  9.0),
(3, 'Quay Blvd',       'vertical', 25.0),
-- District 5 – University    (x 33–67)
(5, 'Scholar Blvd',    'vertical', 41.0),
(5, 'Library Ln',      'vertical', 60.0),
-- District 6 – Tech Park     (x 67–100)
(6, 'Data Blvd',       'vertical', 75.0),
(6, 'Circuit Ave',     'vertical', 93.0);

-- =============================================================
-- 2. COORDINATE-VALIDATION TRIGGERS
--    Prevent inserting / updating a bar outside its district's
--    bounding box.  A 5-unit inset (padding) is enforced to keep
--    bars away from district edges.
-- =============================================================

DELIMITER $$

DROP TRIGGER IF EXISTS trg_bar_coords_insert$$
CREATE TRIGGER trg_bar_coords_insert
BEFORE INSERT ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT;
    DECLARE d_max_x INT;
    DECLARE d_min_y INT;
    DECLARE d_max_y INT;
    DECLARE pad     INT DEFAULT 5;

    SELECT min_x, max_x, min_y, max_y
      INTO d_min_x, d_max_x, d_min_y, d_max_y
      FROM districts
     WHERE district_id = NEW.district_id;

    -- Only validate when the district has bounds defined
    IF d_min_x IS NOT NULL THEN
        IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
        OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Bar coordinates are outside the district safe zone (5-unit padding enforced).';
        END IF;
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_bar_coords_update$$
CREATE TRIGGER trg_bar_coords_update
BEFORE UPDATE ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT;
    DECLARE d_max_x INT;
    DECLARE d_min_y INT;
    DECLARE d_max_y INT;
    DECLARE pad     INT DEFAULT 5;

    -- Only fire when coordinates actually changed
    IF NEW.map_x <> OLD.map_x OR NEW.map_y <> OLD.map_y THEN
        SELECT min_x, max_x, min_y, max_y
          INTO d_min_x, d_max_x, d_min_y, d_max_y
          FROM districts
         WHERE district_id = NEW.district_id;

        IF d_min_x IS NOT NULL THEN
            IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
            OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Bar coordinates are outside the district safe zone (5-unit padding enforced).';
            END IF;
        END IF;
    END IF;
END$$

DELIMITER ;

-- =============================================================
-- 3. VERIFY
-- =============================================================

SELECT
    b.bar_id,
    b.name        AS bar,
    b.map_x,
    b.map_y,
    d.name        AS district,
    d.min_x, d.max_x, d.min_y, d.max_y,
    (d.min_x + 5) AS safe_x_min,
    (d.max_x - 5) AS safe_x_max,
    (d.min_y + 5) AS safe_y_min,
    (d.max_y - 5) AS safe_y_max
FROM bars b
JOIN districts d ON b.district_id = d.district_id
ORDER BY b.bar_id;

SELECT orientation, COUNT(*) AS count
FROM map_streets
GROUP BY orientation;