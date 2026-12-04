-- 008_create_connector_tariffs.sql
-- Links connectors to their tariffs, from connectors[].tariffIds in /api/charging-network/v1/locations

-- This table stores the link between connectors and tariffs, which is a many-to-many relationship. 
-- A connector can have several tariffs, and one tariff can apply to many connectors. The API shows this in its data: 
-- each connector has a tariffIds list, and many stations share the same tariff.

USE afir_database;

CREATE TABLE IF NOT EXISTS connector_tariffs (
    connector_id INT         NOT NULL,   -- references connectors.id
    tariff_id    VARCHAR(50) NOT NULL,   -- references tariffs.id
    PRIMARY KEY (connector_id, tariff_id),
    FOREIGN KEY (connector_id) REFERENCES connectors(id),
    FOREIGN KEY (tariff_id)    REFERENCES tariffs(id)
);