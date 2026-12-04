-- 005_create_tariffs.sql
-- Tariffs (price plans), from /api/charging-network/v1/tariffs
-- Prices and time windows are stored in tariff_elements and tariff_price_components

USE afir_database;

CREATE TABLE IF NOT EXISTS tariffs (
    id              VARCHAR(50)  PRIMARY KEY,  -- e.g. 'FIABCTTRF639245525578865583', Digitraffic tariff ID
    operator_id     VARCHAR(20)  NOT NULL,     -- built from countryCode + '*' + partyId, e.g. 'FI*ABC'
    currency        CHAR(3)      NOT NULL,     -- e.g. 'EUR'
    type            VARCHAR(30)  NOT NULL,     -- e.g. 'AD_HOC_PAYMENT'
    tax_included    VARCHAR(3),                -- taxIncluded, e.g. 'NO'
    start_date_time DATETIME,                  -- startDateTime, converted to UTC
    last_updated    DATETIME,                  -- lastUpdated, converted to UTC
    FOREIGN KEY (operator_id) REFERENCES operators(id)
);