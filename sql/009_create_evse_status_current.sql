-- 009_create_evse_status_current.sql
-- Latest known status per charging point, from /api/charging-network/v1/locations/statuses
-- One row per EVSE, overwritten on every ingest. No history is kept.

USE afir_database;

CREATE TABLE IF NOT EXISTS evse_status_current (
    evse_id           VARCHAR(50) PRIMARY KEY,   -- references evses.id
    status            VARCHAR(20) NOT NULL,      -- statuses[].status, e.g. 'AVAILABLE', 'CHARGING'
    status_changed_at DATETIME,                  -- statuses[].modifiedAt, when the status last changed, UTC
    status_updated_at DATETIME,                  -- statuses[].lastUpdatedAt, when Digitraffic last updated it, UTC
    fetched_at        DATETIME NOT NULL,         -- set by your ingest when this row was last written, UTC
    INDEX idx_status (status),                   -- you filter on status, so index it (R1)
    FOREIGN KEY (evse_id) REFERENCES evses(id)
);