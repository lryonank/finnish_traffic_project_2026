-- 006_create_tariff_elements.sql
-- Time windows of a tariff, from tariffs[].elements[] in /api/charging-network/v1/tariffs

USE afir_database;

CREATE TABLE IF NOT EXISTS tariff_elements (
    tariff_id     VARCHAR(100)     NOT NULL,
    element_index TINYINT UNSIGNED NOT NULL,  -- position in the tariff's elements list
    start_time    CHAR(5),                    -- restrictions.startTime, e.g. '07:00'
    end_time      CHAR(5),                    -- restrictions.endTime, e.g. '20:00'
    PRIMARY KEY (tariff_id, element_index),
    CONSTRAINT fk_elements_tariff FOREIGN KEY (tariff_id)
        REFERENCES tariffs (id) ON DELETE CASCADE
);