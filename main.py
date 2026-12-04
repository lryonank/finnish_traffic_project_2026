
# this is the main file which is the entry point for everything
import logging
import os

import mysql.connector
import requests
from dotenv import load_dotenv
import time

from datetime import datetime


load_dotenv()

BASE_URL = "https://afir.digitraffic.fi/api/charging-network/v1"
HEADERS = {
    "Digitraffic-User": os.getenv("DIGITRAFFIC_USER", "YourName/ChargingApp 0.1"),
    "Accept": "application/json",
}

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)

# this is helper function for datetimes
def parse_timestamp(value):
    if value is None:
        return None
    # Python's fromisoformat does not accept the trailing "Z" in older versions,
    # so replace it with an explicit UTC offset
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    # MariaDB DATETIME has no timezone, so store it as UTC without the offset
    return dt.replace(tzinfo=None)

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PWD"),
        database=os.getenv("DB_NAME"),
    )


def fetch_operators():
    res = requests.get(f"{BASE_URL}/operators", headers=HEADERS, timeout=10)
    print(res.headers)
    res.raise_for_status()
    return res.json()["features"]

def fetch_locations():
    locations = []
    params = {}
    while True:
        res = requests.get(f"{BASE_URL}/locations", headers=HEADERS, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        locations.extend(data["features"])
        next_cursor = data.get("pagination", {}).get("nextCursor")
        if not next_cursor:
            break
        params = {"cursor": next_cursor}
        time.sleep(2)  # pause between pages, as the fair-use guidance suggests
    return locations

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
        time.sleep(2)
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


def main():
    while True:
        choice = input("Choose what you want to do\n 0: quit \n 1: fetch operators \n 2: fetch locations \n ").strip()
        if choice == "0":
            break
        elif choice == "1":
            fetch_and_save_operators()
        elif choice == "2":
            fetch_and_save_locations()
        else:
            print("Unknown option.")


if __name__ == "__main__":
    main()