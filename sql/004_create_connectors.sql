-- 004_create_connectors.sql

-- Plugs per charging point, from evses[].connectors[] in /api/charging-network/v1/locations
-- this should be separate table because it is continuation of evses and the unknown amount of them
-- connectors are found under evses data since they are the charging equipments that the location has 

-- connector field does not have id so artificial primary key is created in this script

USE afir_database;

CREATE TABLE IF NOT EXISTS connectors (
    evse_id            VARCHAR(50)      NOT NULL, 	-- references evses.id
    connector_index    TINYINT UNSIGNED NOT NULL,	-- position in the evse's connectors list, starting at 0
    power_type         VARCHAR(20)      NOT NULL,	-- connectors[].powerType, e.g. 'DC' or 'AC'
    standard           VARCHAR(50)      NOT NULL,	-- connectors[].standard, e.g. 'IEC_62196_T2_COMBO'
    format             VARCHAR(20),					-- connectors[].format, e.g. 'CABLE' or 'SOCKET'
    max_voltage        INT,							-- connectors[].maxVoltage, in volts
    max_amperage       INT,							-- connectors[].maxAmperage, in amperes
    max_electric_power INT,							-- connectors[].maxElectricPower, in watts (80000 = 80 kW)
    created_at         DATETIME,
    modified_at        DATETIME,
    PRIMARY KEY (evse_id, connector_index),
    CONSTRAINT fk_connectors_evse FOREIGN KEY (evse_id) REFERENCES evses (id)
);