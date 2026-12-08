A README with the steps:

The purpose of this web application is to create MySQL/MariaDB  database for Charging-point availability in Finland. The data will come from Digitraffic Charging (AFIR) open data API. 
Data source: Digitraffic, licensed CC BY 4.0. https://www.digitraffic.fi

## What it does

Creates the database `afir_database` with nine tables, using the SQL files in `sql/`. 
Fetches operators, locations, charging points (EVSEs), connectors, tariffs, connector-tariff links and live charging status from the Digitraffic AFIR API, and saves them to that database. Running a step again updates existing rows instead of duplicating them.
Serves the stored data through a REST API (`application.py`).
Shows the data on a web page: summary cards, a status chart, a map with energy prices, a locations table and a tariffs table.

## Requirements 

- Python 3.11 or newer
- MySQL or MariaDB (tested with MariaDB 10.4, shipped with XAMPP)
- An internet connection for the Digitraffic API, Chart.js, Leaflet and OpenStreetMap map tiles


## SQL Database Installation (sql/ folder)

Start MySQL or MariaDB first.
 
Database can be crated two ways: 

1. After setting up Python, run `python setup_database.py`. It runs every file in `sql/` in filename order. Running it again is safe.

2. Run the files one at a time in phpMyAdmin or MySQL Workbench, in numeric order:

Each script has more explination what is the purspose of the script and where is the specific data located in the Digitraffic sources. The information is not relevant for the user as such, but it can be used as source references if needed.

File 000: Create the project database by running: 000_create_database.sql
File 001: Create the list of operators by running: 001_create_operators.sql
File 002: Create the list of locations (stations) by running: 002_create_locations.sql
File 003: Create the list of charging points by running: 03_create_evses.sql
File 004: Create the list of charging point conncectors by running: 004_create_connectors.sql
File 005: Create the list of tariffs by running: 005_create_tariffs.sql
File 006: Create the list of tariff elements by running: 006_create_tariff_elements.sql
File 007: Create the list of tariff price components by running: 007_create_tariff_price_components.sql
File 008: Create the list of tariff connectors by running: 008_create_connector_tariffs.sql
File 009: Create the list of current status of charging point by running: 009_create_evse_status_current.sql

After running all the scripts the database frmae is ready to receive data which can be received through the python scripts in the Project folder. 


## Update the data (python: main.py)

MySQL connection must be up and running before starting this step. 

Clone the Project repository to PyCharm. 
For the environment (.env) user needs their owns credentials. There is file called .env.example file that sets the requirements needed. User can make their own .env file in based on their own setup. Note, that the user shoulf not to commit .env to any open source page such as GitHub as it contains secrects (password for example, even though password is not needed in this exercise.)

After environment is updated run the main.py file in PyCharm and go through all numbers from 1 to 7. User can run the steps as many times as they wish, the data will not be dublicated based on the fetching and saving of the data. Option 7 should be run last, since it refreshes the status shown on the page. Each updating step will take between 0,5 to minutes to upload so the user should wait for the file to notify that the data was updated. The application will also notify in case of an error, but it will not stop running. 
 
Digitraffic's fair-use guidance is respected: the program pauses two seconds between pages.


## Start the API and the web page (python: application.py)

Open http://127.0.0.1:5000 in a browser.
- **Summary cards** show the total number of charging points, how many are available, how many are
  charging, and how many operators are in the data.
- **Status by operator** is a bar chart. Each bar group is one operator, and each colour is one status.
- **Locations** is a table of charging locations. Type a city name, such as `Lahti`, and press Search
  or Enter to filter. Use Previous and Next to move through the pages.

If the page shows a red message, the API could not be reached or returned an error. Check that
`application.py` is running and that MySQL or MariaDB is started.

## API endpoints

| Route | Description |
|---|---|
| `GET /api/locations` | Locations. Query parameters: `limit` (1–200, default 50), `offset`, `city`. |
| `GET /api/locations/<id>` | One location. |
| `GET /api/evses` | Charging points with current status. Parameters: `location_id`, `status`, `limit`, `offset`. |
| `GET /api/evses/<id>` | One charging point, with its connectors. |
| `GET /api/summary/status-by-operator` | Count of charging points per operator and status. |

Every successful response has the shape `{"data": ..., "meta": {...}}`. Every error has the shape
`{"error": {"status": ..., "message": ...}}`. The API returns 200 for success, 400 for bad parameters,
404 for unknown routes or items, and 405 for the wrong HTTP method.

## Project structure

setup_database.py Creates the database from the sql/ files
sql/ One SQL file per table, in creation order
requirements.txt Pinned Python dependencies
.env.example Settings template, no real credentials
main.py Command-line ingest from Digitraffic
application.py Flask API and web page route
templates/index.html Web page


## Known data limitations

- Some tariffs are VAT-exempt variants with no `type` or start date. Those fields are stored as empty.
- Some locations have no name in the feed, so `name` allows empty values.
- 132 tariff IDs referenced by connectors are not in the tariffs feed, so 668 connector-tariff links are
  skipped during ingest.
- The feed can return the same location or connector more than once. The database keeps one row per
  unique ID.
- The locations table is a snapshot. Re-running option 2 can add or update locations as the feed changes.

# The use of AI in this project

This Project has been written and designed by the author, however, most of the steps has been checked with Claude AI so that they work and if there were some errors Claude helped with debugging them. 

Web page has been fully created by AI, author has only asked the AI to build the page as required in step R4 of the Project which was not mandatory for the author. Auhtor also asked AI to add the map to the web page. Web page usability is not up to business level, but its purpose is to visualize some of the data. The web page data is not optimal at all from user perspective. Author did not want to prolong returnign of the Project any longer so the page is now what it is, at least the map brought happiness to the author.  
