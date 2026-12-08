-- 003_create_evses.sql
-- Charging points (EVSEs) per location, created from features[].properties.evses[] in /api/charging-network/v1/locations
-- this should be separate table because the amount of charging points per location is unknown and This is a one-to-many relationship: 
-- one location has many EVSEs, and each EVSE belongs to one location. The status data also refers to EVSE IDs, so evses.id will be 
-- the key that status readings link to later.

USE afir_database;

CREATE TABLE IF NOT EXISTS evses (
    id                 	VARCHAR(50) PRIMARY KEY,  -- e.g. 'FI*ABC*E0222*1010*8', Digitraffic EVSE ID
    location_id        	VARCHAR(50) NOT NULL,     -- references locations.id
    physical_reference 	VARCHAR(255),              -- evses[].physicalReference, e.g. '8'
    created_at			DATETIME,                 -- properties.createdAt
    modified_at        	DATETIME,                 -- evses[].modifiedAt, converted to UTC
    FOREIGN KEY (location_id) REFERENCES locations(id)
);