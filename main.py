
# this is the main file for the database content fetching and saving
# run the file with: python.py

import logging
import os

import mysql.connector
import requests
from dotenv import load_dotenv
import time

from datetime import datetime, timezone

load_dotenv()

# Base url for the open data location.
BASE_URL = "https://afir.digitraffic.fi/api/charging-network/v1"
# The page does not require registration se header is using "Digitraffic-user" which is
# menationed as allows access header in Digitraffic API
HEADERS = {
    "Digitraffic-User": os.getenv("DIGITRAFFIC_USER", "YourName/ChargingApp 0.1"),
    "Accept": "application/json",
}

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)

# this is connection function
def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PWD"),
        database=os.getenv("DB_NAME"),
    )

# this is helper function for datetimes in the file
def parse_timestamp(value):
    if value is None:
        return None
    # Python's fromisoformat does not accept the trailing "Z" in older versions,
    # so replace it with an explicit UTC offset
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    # MariaDB DATETIME has no timezone, so store it as UTC without the offset
    return dt.replace(tzinfo=None)

# This is parent check that works for any table that has missing parent values
# Code received from Claude
def find_missing_ids(table, ids):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"SELECT id FROM {table}")
            db_ids = {row[0] for row in cursor.fetchall()}
    finally:
        conn.close()
    return set(ids) - db_ids


# This is helper function for all location and tariff sources using pagination
def fetch_all(path, key):
    # Follow pagination.nextCursor until the feed is exhausted and return all items under `key`
    items = []
    params = {}
    while True:
        res = requests.get(f"{BASE_URL}/{path}", headers=HEADERS, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        items.extend(data[key])
        next_cursor = data.get("pagination", {}).get("nextCursor")
        if not next_cursor:
            break
        params = {"cursor": next_cursor}
        # pause 2 sec between pages so that the source does not become overwhelmed
        time.sleep(2)
    return items

# here we have all the named fetching functions
# operators are not using pagination so the request needs to be specified here
def fetch_operators():
    res = requests.get(f"{BASE_URL}/operators", headers=HEADERS, timeout=10)
    res.raise_for_status()
    return res.json()

def fetch_locations():
    return fetch_all("locations", "features")

# charging point data is nested in location hence the fetching is flattened with
# location, but there must be function for fetch_evses as well
def flatten_evses(locations):
    evses = []
    for feature in locations:
        props = feature["properties"]
        for ev in props.get("evses") or []:
            evses.append({**ev, "location_id": props["id"]})
    return evses



# connectors data is nested in evses hence the fetching is flattened from the same
# locations download, with the parent evse ID and their position.
def flatten_connectors(locations):
    connectors = []
    for feature in locations:
        for ev in feature["properties"].get("evses") or []:
            for index, conn in enumerate(ev.get("connectors") or []):
                connectors.append({
                    **conn,
                    "evse_id": ev["id"],
                    "connector_index": index,
                })
    return connectors



def flatten_connector_tariffs(locations):
    rows = set()
    for feature in locations:
        for ev in feature["properties"].get("evses") or []:
            for index, conn in enumerate(ev.get("connectors") or []):
                for tariff_id in conn.get("tariffIds") or []:
                    rows.add((ev["id"], index, tariff_id))
    return sorted(rows)

def fetch_statuses():
    return fetch_all("locations/statuses", "statuses")


# Here are the functions to save the data into SQL database
# ON DUPLICATE KEY UPDATE clause in each insert makes the reruns safe hence fills
# idempotent requirements
def save_operators(operators):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for op in operators:
                cursor.execute(
                    """
                    INSERT INTO operators (id, party_id, country_code, name, website)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        party_id = VALUES(party_id),
                        country_code = VALUES(country_code),
                        name = VALUES(name),
                        website = VALUES(website)
                    """,
                    (
                        op["id"],
                        op["partyId"],
                        op["countryCode"],
                        op["details"]["name"],
                        op["details"].get("website"),
                    ),
                )
        conn.commit()
        log.info("saved %d operators", len(operators))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def save_locations(locations):
    conn = get_connection()
    # this is to cover only unique id's int the database
    log.info("distinct ids: %d", len({f["properties"]["id"] for f in locations}))
    try:
        with conn.cursor() as cursor:
            for feature in locations:
                props = feature["properties"]
                coords = feature["geometry"]["coordinates"]
                address = props.get("address") or {}
                cursor.execute(
                    """
                    INSERT INTO locations (
                        id, operator_id, name, parking_type, street,
                        city, postal_code, longitude, latitude, created_at, modified_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        operator_id = VALUES(operator_id),
                        name = VALUES(name),
                        parking_type = VALUES(parking_type),
                        street = VALUES(street),
                        city = VALUES(city),
                        postal_code = VALUES(postal_code),
                        longitude = VALUES(longitude),
                        latitude = VALUES(latitude),
                        created_at = VALUES(created_at),
                        modified_at = VALUES(modified_at)
                    """,
                    (
                        props["id"],
                        props["operator"]["id"],
                        props.get("name"),
                        props.get("parkingType"),
                        address.get("street"),
                        address.get("city"),
                        address.get("postalCode"),
                        coords[0],  # longitude
                        coords[1],  # latitude
                        parse_timestamp(props["createdAt"]),
                        parse_timestamp(props["modifiedAt"]),
                    ),
                )
        conn.commit()
        # when database updates successfully python shows the stats
        log.info("saved %d locations (%d unique)", len(locations), len({f["properties"]["id"] for f in locations}))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def save_evses(evses):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for ev in evses:
                cursor.execute(
                    """
                    INSERT INTO evses (id, location_id, physical_reference, created_at, modified_at)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        location_id = VALUES(location_id),
                        physical_reference = VALUES(physical_reference),
                        created_at = VALUES(created_at),
                        modified_at = VALUES(modified_at)
                    """,
                    (
                        ev["id"],
                        ev["location_id"],
                        ev.get("physicalReference"),
                        parse_timestamp(ev.get("createdAt")),
                        parse_timestamp(ev.get("modifiedAt")),
                    ),
                )
        conn.commit()
        log.info("saved %d Charging Points (evses)", len(evses))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_connectors(connectors):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for c in connectors:
                cursor.execute(
                    """
                    INSERT INTO connectors (
                        evse_id, connector_index, power_type, standard, format,
                        max_voltage, max_amperage, max_electric_power, created_at, modified_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        power_type = VALUES(power_type),
                        standard = VALUES(standard),
                        format = VALUES(format),
                        max_voltage = VALUES(max_voltage),
                        max_amperage = VALUES(max_amperage),
                        max_electric_power = VALUES(max_electric_power),
                        created_at = VALUES(created_at),
                        modified_at = VALUES(modified_at)
                    """,
                    (
                        c["evse_id"],
                        c["connector_index"],
                        c.get("powerType"),
                        c.get("standard"),
                        c.get("format"),
                        c.get("maxVoltage"),
                        c.get("maxAmperage"),
                        c.get("maxElectricPower"),
                        parse_timestamp(c.get("createdAt")),
                        parse_timestamp(c.get("modifiedAt")),
                    ),
                )
        conn.commit()
        log.info("saved %d connectors", len(connectors))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_tariffs(tariffs):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for t in tariffs:
                cursor.execute(
                    """
                    INSERT INTO tariffs (id, party_id, country_code, currency, type,
                                         tax_included, start_date_time, last_updated)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        party_id = VALUES(party_id),
                        country_code = VALUES(country_code),
                        currency = VALUES(currency),
                        type = VALUES(type),
                        tax_included = VALUES(tax_included),
                        start_date_time = VALUES(start_date_time),
                        last_updated = VALUES(last_updated)
                    """,
                    (
                        t["id"],
                        t["partyId"],
                        t["countryCode"],
                        t["currency"],
                        t.get("type"),
                        t.get("taxIncluded"),
                        parse_timestamp(t.get("startDateTime")),
                        parse_timestamp(t.get("lastUpdated")),
                    ),
                )

                # Elements have no ID, so replace them: deleting the elements also
                # deletes their price components, through ON DELETE CASCADE.
                cursor.execute("DELETE FROM tariff_elements WHERE tariff_id = %s", (t["id"],))
                for e_index, element in enumerate(t.get("elements") or []):
                    restrictions = element.get("restrictions") or {}
                    cursor.execute(
                        """
                        INSERT INTO tariff_elements (tariff_id, element_index, start_time, end_time)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (t["id"], e_index, restrictions.get("startTime"), restrictions.get("endTime")),
                    )
                    for c_index, pc in enumerate(element.get("priceComponents") or []):
                        cursor.execute(
                            """
                            INSERT INTO tariff_price_components
                                (tariff_id, element_index, component_index, type, price, vat, step_size)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """,
                            (t["id"], e_index, c_index, pc["type"], pc["price"], pc.get("vat"), pc.get("stepSize")),
                        )
        conn.commit()
        log.info("saved %d tariffs", len(tariffs))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def save_statuses(statuses):
    fetched_at = datetime.now(timezone.utc).replace(tzinfo=None)
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for s in statuses:
                cursor.execute(
                    """
                    INSERT INTO evse_status_current (
                        evse_id, status, status_changed_at, status_updated_at, fetched_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        status = VALUES(status),
                        status_changed_at = VALUES(status_changed_at),
                        status_updated_at = VALUES(status_updated_at),
                        fetched_at = VALUES(fetched_at)
                    """,
                    (
                        s["evseId"],
                        s["status"],
                        parse_timestamp(s.get("modifiedAt")),
                        parse_timestamp(s.get("lastUpdatedAt")),
                        fetched_at,
                    ),
                )
        conn.commit()
        log.info("saved %d evse statuses", len(statuses))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# Here are the action function to fetch and save the above defined operations

def fetch_and_save_operators():
    try:
        operators = fetch_operators()
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return
    try:
        save_operators(operators)
    except Exception as e:
        log.error("database write failed: %s", e)

def fetch_and_save_locations():
    try:
        locations = fetch_locations()
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return
    try:
        save_locations(locations)
    except Exception:
        log.exception("database write failed")

def fetch_and_save_evses():
    try:
        locations = fetch_locations()
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return

    evses = flatten_evses(locations)
    try:
        missing = find_missing_ids("locations", {ev["location_id"] for ev in evses})
    except Exception:
        log.exception("could not read locations from the database")
        return

    log.info("evses: %d, parents missing from database: %d", len(evses), len(missing))
    if missing:
        log.error("example missing parent: %s", next(iter(missing)))
        return

    try:
        save_evses(evses)
    except Exception:
        log.exception("database write failed")

def fetch_and_save_connectors():
    try:
        locations = fetch_locations()
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return

    connectors = flatten_connectors(locations)
    try:
        missing = find_missing_ids("evses", {c["evse_id"] for c in connectors})
    except Exception:
        log.exception("could not read evses from the database")
        return

    log.info("connectors: %d, parent evses missing from database: %d", len(connectors), len(missing))
    if missing:
        log.error("example missing evse: %s", next(iter(missing)))
        return

    try:
        save_connectors(connectors)
    except Exception:
        log.exception("database write failed")


def save_connector_tariffs(rows):
    """Rebuild the links from the latest snapshot, in one transaction, sent in batches."""
    BATCH_SIZE = 500
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM connector_tariffs")
            sql = "INSERT INTO connector_tariffs (evse_id, connector_index, tariff_id) VALUES (%s, %s, %s)"
            for start in range(0, len(rows), BATCH_SIZE):
                cursor.executemany(sql, rows[start:start + BATCH_SIZE])
        conn.commit()
        log.info("saved %d connector-tariff links", len(rows))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def fetch_and_save_tariffs():
    try:
        tariffs = fetch_all("tariffs", "tariffs")
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return
    try:
        save_tariffs(tariffs)
    except Exception:
        log.exception("database write failed")


def fetch_and_save_connector_tariffs():
    try:
        locations = fetch_locations()
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return

    rows = flatten_connector_tariffs(locations)
    try:
        missing = find_missing_ids("tariffs", {tariff_id for _, _, tariff_id in rows})
    except Exception:
        log.exception("could not read tariffs from the database")
        return

    log.info("connector-tariff links: %d, tariffs missing from database: %d", len(rows), len(missing))
    if missing:
        log.warning("skipping links to %d tariffs not in the feed, example: %s", len(missing), next(iter(missing)))
        rows = [r for r in rows if r[2] not in missing]

    try:
        save_connector_tariffs(rows)
    except Exception:
        log.exception("database write failed")

def fetch_and_save_statuses():
    try:
        statuses = fetch_statuses()
    except requests.RequestException as e:
        log.error("Digitraffic request failed: %s", e)
        return

    try:
        missing = find_missing_ids("evses", {s["evseId"] for s in statuses})
    except Exception:
        log.exception("could not read evses from the database")
        return

    log.info("statuses: %d, parent evses missing from database: %d", len(statuses), len(missing))
    if missing:
        log.warning("skipping statuses for %d evses not in the database, example: %s",
                    len(missing), next(iter(missing)))
        statuses = [s for s in statuses if s["evseId"] not in missing]

    try:
        save_statuses(statuses)
    except Exception:
        log.exception("database write failed")


# This is the main user menu structure
def main():
    while True:
        choice = input(
            "Choose what you want to do\n 0: quit \n 1: fetch operators \n 2: fetch locations \n "
            "3: fetch charging points (evses) \n 4: fetch connectors \n 5: fetch tariffs \n "
            "6: fetch connector tariffs \n 7: fetch connector status \n ").strip()
        if choice == "0":
            break
        elif choice == "1":
            fetch_and_save_operators()
        elif choice == "2":
            fetch_and_save_locations()
        elif choice == "3":
            fetch_and_save_evses()
        elif choice == "4":
            fetch_and_save_connectors()
        elif choice == "5":
            fetch_and_save_tariffs()
        elif choice == "6":
            fetch_and_save_connector_tariffs()
        elif choice == "7":
            fetch_and_save_statuses()
        else:
            print("Choose number between 0 and 6")


if __name__ == "__main__":
    main()

