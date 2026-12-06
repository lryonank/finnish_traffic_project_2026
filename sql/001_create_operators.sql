-- 001_create_operators.sql
-- this file creates table for operators used in the application
-- Charge point operators, from /api/charging-network/v1/operators

-- this connects the operators to database that was just created in step 000
USE afir_database;

CREATE TABLE IF NOT EXISTS operators (
    id           VARCHAR(20)  PRIMARY KEY,   -- e.g. 'FI*ABC' as defined in Digitraffic AFIR API
    party_id     VARCHAR(10)  NOT NULL,      -- e.g. 'ABC' as defined in Digitraffic AFIR API
    country_code CHAR(2)      NOT NULL,      -- e.g. 'FI'
	-- name of the operator, comes from details.name in Digitraffic AFIR API. Operator must have name
    name         VARCHAR(255) NOT NULL,   
	-- website of the operator, comes from details.website in Digitraffic AFIR API. Location may be missing website hence option can be null
    website      VARCHAR(500)                
);
