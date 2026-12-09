-- 007_create_tariff_price_components.sql
-- Prices of a tariff element, from tariffs[].elements[].priceComponents[] in /api/charging-network/v1/tariffs
-- Price components have no ID in the feed, so the key is the element's key plus the component's position.


USE afir_database;

CREATE TABLE IF NOT EXISTS tariff_price_components (
    tariff_id       VARCHAR(100)     NOT NULL,
    element_index   TINYINT UNSIGNED NOT NULL,
    component_index TINYINT UNSIGNED NOT NULL,  -- position in priceComponents
    type            VARCHAR(20)      NOT NULL,  -- e.g. 'ENERGY'
    price           DECIMAL(10,4)    NOT NULL,
    vat             DECIMAL(5,2),
    step_size       INT,
    PRIMARY KEY (tariff_id, element_index, component_index),
    CONSTRAINT fk_components_element FOREIGN KEY (tariff_id, element_index)
        REFERENCES tariff_elements (tariff_id, element_index) ON DELETE CASCADE
);
