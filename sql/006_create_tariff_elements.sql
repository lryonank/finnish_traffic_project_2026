-- 006_create_tariff_elements.sql
-- Time windows of a tariff, from tariffs[].elements[] in /api/charging-network/v1/tariffs

USE afir_database;

CREATE TABLE IF NOT EXISTS tariff_elements (
    id          	INT AUTO_INCREMENT PRIMARY KEY,  	-- surrogate key, the API gives elements no ID
    tariff_id   	VARCHAR(50) NOT NULL,            	-- references tariffs.id
    start_time  	TIME,                            	-- elements[].restrictions.startTime, e.g. '07:00', local time
    end_time    	TIME,                            	-- elements[].restrictions.endTime, e.g. '20:00', local time
    FOREIGN KEY (tariff_id) REFERENCES tariffs(id)
);