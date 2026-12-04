-- 004_create_connectors.sql

-- Plugs per charging point, from evses[].connectors[] in /api/charging-network/v1/locations
-- this should be separate table because it is continuation of evses and the unknown amount of them
-- connectors are found under evses data since they are the charging equipments that the location has 

-- connector field does not have id so artificial primary key is created in this script

USE afir_database;

CREATE TABLE IF NOT EXISTS connectors (
    id                 	INT AUTO_INCREMENT PRIMARY KEY,  	-- surrogate key, the API gives connectors no ID
    evse_id            	VARCHAR(50) NOT NULL,            	-- references evses.id
    power_type         	VARCHAR(10) NOT NULL,            	-- connectors[].powerType, e.g. 'DC' or 'AC'
    standard           	VARCHAR(50) NOT NULL,            	-- connectors[].standard, e.g. 'IEC_62196_T2_COMBO'
    max_voltage        	INT,                             	-- connectors[].maxVoltage, in volts
    max_amperage       	INT,                             	-- connectors[].maxAmperage, in amperes
    max_electric_power 	INT,                            	-- connectors[].maxElectricPower, in watts (80000 = 80 kW)
    created_at			DATETIME,							-- connectors[].modifiedAt, converted to UTC
    modified_at        	DATETIME,                        	-- connectors[].modifiedAt, converted to UTC
    UNIQUE KEY uq_connector (evse_id, standard),        	-- one plug of each standard per charging point
    FOREIGN KEY (evse_id) REFERENCES evses(id)
);