# finnish_traffic_project_2026
Small web application that pulls alternative fuel charging Network open data from Digitraffic, stores it in a database, serves it back through an API and shows it changing on screen while you watch.


install the database server


Document it. In the README, 

state the database as MariaDB 10.4 (or MySQL 8, if you want to support both), so the grader installs the same thing.

run the scripts in numeric order

-- Create the project database:
000_create_database.sql

-- Create the list of operators:
001_create_operators.sql


create an empty database
run the schema script
set the .env values
run the ingest
then start the server
R5 says the demo is run from a clean clone, so every step should be written down.



start by
000_create_database.sql

operators
001_create_operators.sql

locations (stations)
002_create_locations.sql

muuta scriptiin että nimi voi olla null
Document that the API returned 4,862 features, but only 4,771 distinct IDs, so 91 locations appeared more than once. 
The database stores one row per ID, so 4,771 rows is correct.

evses
003_create_evses.sql

connectors
004_create_connectors.sql

tariffs
005_create_tariffs.sql

tariff_elements
006_create_tariff_elements.sql

tariff_price_components
007_create_tariff_price_components.sql

connector_tariffs
008_create_connector_tariffs.sql

evse_status_current
009_create_evse_status_current.sql




charging-project/
├── main.py              # the one entry point: menu or subcommands
├── config.py            # reads settings from .env
├── db.py                # connection and schema creation
├── api_client.py        # one HTTP client: Digitraffic-User header, timeouts, retries
├── ingest/
│   ├── locations.py
│   ├── evses.py
│   ├── connectors.py
│   ├── tariffs.py       # tariffs, tariff_elements, tariff_price_components, connector_tariffs
│   └── evse_status.py
├── scheduler.py         # optional: runs the refresh jobs on a timer
├── schema.sql
├── requirements.txt
├── .env.example
└── README.md

