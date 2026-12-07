-- 002_create_locations
-- this file creates table for operators used in the application
-- Charge point operators, from /api/charging-network/v1/locations

USE afir_database;

CREATE TABLE IF NOT EXISTS locations (
    id				VARCHAR(50)   PRIMARY KEY,  	-- e.g. 'FI-ABC-639122790607860521', Digitraffic location ID
    operator_id  	VARCHAR(20)   NOT NULL,      	-- references operators.id, e.g. 'FI*ABC'
    name         	VARCHAR(255),      				-- Name of the location comes through properties.name
    parking_type 	VARCHAR(50),                 	-- properties.parkingType
    street       	VARCHAR(255),                	-- properties.address.street
    city         	VARCHAR(100),                	-- properties.address.city
    postal_code  	VARCHAR(10),                 	-- properties.address.postalCode
    longitude    	DECIMAL(9,6) NOT NULL,       	-- geometry.coordinates[0]
    latitude     	DECIMAL(9,6) NOT NULL,      	-- geometry.coordinates[1]
    created_at   	DATETIME,                    	-- properties.createdAt
    modified_at  	DATETIME,                    	-- properties.modifiedAt
    FOREIGN KEY (operator_id) REFERENCES operators(id)
);