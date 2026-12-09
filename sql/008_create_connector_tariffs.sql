-- 008_create_connector_tariffs.sql
-- Links connectors to their tariffs, from connectors[].tariffIds in /api/charging-network/v1/locations

-- This table stores the link between connectors and tariffs, which is a many-to-many relationship. 
-- A connector can have several tariffs, and one tariff can apply to many connectors. The API shows this in its data: 
-- each connector has a tariffIds list, and many stations share the same tariff.

USE afir_database;

CREATE TABLE IF NOT EXISTS connector_tariffs (
    evse_id         VARCHAR(50)      NOT NULL,
    connector_index TINYINT UNSIGNED NOT NULL,
    tariff_id       VARCHAR(100)     NOT NULL,
    PRIMARY KEY (evse_id, connector_index, tariff_id),
    CONSTRAINT fk_ct_connector FOREIGN KEY (evse_id, connector_index)
        REFERENCES connectors (evse_id, connector_index) ON DELETE CASCADE,
    CONSTRAINT fk_ct_tariff FOREIGN KEY (tariff_id)
        REFERENCES tariffs (id) ON DELETE CASCADE
);