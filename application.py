
# This is REST API over the stored charging data. Run with: python api.py

import logging
from datetime import datetime
from decimal import Decimal

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from main import get_connection

# this is for the web page connection
from flask import render_template

log = logging.getLogger(__name__)
app = Flask(__name__)
MAX_LIMIT = 200


class ApiError(Exception):
    """An error we raise on purpose, with an HTTP status and a message for the client."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------- helpers ----------

def ok(data, **meta):
    # every successful response has the same shape: data plus meta
    return jsonify({"data": data, "meta": meta}), 200


def clean(row):
    """Convert database values to JSON-safe values: datetimes to ISO text, decimals to floats."""
    out = {}
    for key, value in row.items():
        if isinstance(value, datetime):
            out[key] = value.isoformat() + "Z"  # stored as UTC
        elif isinstance(value, Decimal):
            out[key] = float(value)
        else:
            out[key] = value
    return out


def query(sql, params=()):
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    finally:
        conn.close()


def paging():
    try:
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))
    except ValueError:
        raise ApiError(400, "limit and offset must be whole numbers")
    if not 1 <= limit <= MAX_LIMIT:
        raise ApiError(400, f"limit must be between 1 and {MAX_LIMIT}")
    if offset < 0:
        raise ApiError(400, "offset must be 0 or more")
    return limit, offset


# ---------- error handling: every error is JSON with the same shape ----------

@app.errorhandler(ApiError)
def handle_api_error(e):
    return jsonify({"error": {"status": e.status, "message": e.message}}), e.status


@app.errorhandler(HTTPException)
def handle_http_error(e):
    # covers 404 for unknown routes and 405 for the wrong method
    return jsonify({"error": {"status": e.code, "message": e.description}}), e.code


@app.errorhandler(Exception)
def handle_unexpected(e):
    log.exception("unhandled error")
    # the client gets no internal details, only the log does
    return jsonify({"error": {"status": 500, "message": "internal server error"}}), 500


# ---------- locations ----------

@app.get("/api/locations")
def list_locations():
    limit, offset = paging()
    city = request.args.get("city")
    where = "WHERE city = %s" if city else ""
    params = [city] if city else []

    total = query(f"SELECT COUNT(*) AS n FROM locations {where}", params)[0]["n"]
    rows = query(
        f"""SELECT id, operator_id, name, city, latitude, longitude
            FROM locations {where}
            ORDER BY id LIMIT %s OFFSET %s""",
        params + [limit, offset],
    )
    return ok([clean(r) for r in rows], total=total, limit=limit, offset=offset)


@app.get("/api/locations/<location_id>")
def get_location(location_id):
    rows = query(
        """SELECT id, operator_id, name, parking_type, street, city, postal_code,
                  latitude, longitude
           FROM locations WHERE id = %s""",
        (location_id,),
    )
    if not rows:
        raise ApiError(404, f"location '{location_id}' not found")
    return ok(clean(rows[0]))


# ---------- charging points ----------

@app.get("/api/evses")
def list_evses():
    limit, offset = paging()
    filters, params = [], []
    if request.args.get("location_id"):
        filters.append("e.location_id = %s")
        params.append(request.args["location_id"])
    if request.args.get("status"):
        filters.append("s.status = %s")
        params.append(request.args["status"])
    where = ("WHERE " + " AND ".join(filters)) if filters else ""
    base = "FROM evses e LEFT JOIN evse_status_current s ON s.evse_id = e.id"

    total = query(f"SELECT COUNT(*) AS n {base} {where}", params)[0]["n"]
    rows = query(
        f"""SELECT e.id, e.location_id, e.physical_reference, s.status, s.status_changed_at
            {base} {where}
            ORDER BY e.id LIMIT %s OFFSET %s""",
        params + [limit, offset],
    )
    return ok([clean(r) for r in rows], total=total, limit=limit, offset=offset)


@app.get("/api/evses/<evse_id>")
def get_evse(evse_id):
    rows = query(
        """SELECT e.id, e.location_id, e.physical_reference, s.status, s.status_changed_at
           FROM evses e LEFT JOIN evse_status_current s ON s.evse_id = e.id
           WHERE e.id = %s""",
        (evse_id,),
    )
    if not rows:
        raise ApiError(404, f"evse '{evse_id}' not found")

    evse = clean(rows[0])
    evse["connectors"] = [
        clean(c) for c in query(
            """SELECT connector_index, power_type, standard, format, max_electric_power
               FROM connectors WHERE evse_id = %s ORDER BY connector_index""",
            (evse_id,),
        )
    ]
    return ok(evse)


# ---------- aggregate ----------

@app.get("/api/summary/status-by-operator")
def status_by_operator():
    rows = query(
        """SELECT o.name AS operator, s.status, COUNT(*) AS evse_count
           FROM evse_status_current s
           JOIN evses e     ON e.id = s.evse_id
           JOIN locations l ON l.id = e.location_id
           JOIN operators o ON o.id = l.operator_id
           GROUP BY o.name, s.status
           ORDER BY o.name, s.status"""
    )
    return ok([clean(r) for r in rows], groups=len(rows))

# this is the connection from flask to webpage
@app.get("/")
def index():
    return render_template("index.html")

# This is the connection to the map on the web page
@app.get("/api/map")
def map_points():
    rows = query(
        """SELECT l.id, l.name, l.city, l.latitude, l.longitude,
                  (SELECT COUNT(*) FROM evses e
                    WHERE e.location_id = l.id) AS evse_count,
                  (SELECT COUNT(*) FROM evses e
                     JOIN evse_status_current s ON s.evse_id = e.id
                    WHERE e.location_id = l.id AND s.status = 'AVAILABLE') AS available_count,
                  (SELECT MIN(pc.price) FROM evses e
                     JOIN connectors c ON c.evse_id = e.id
                     JOIN connector_tariffs ct ON ct.evse_id = c.evse_id
                                              AND ct.connector_index = c.connector_index
                     JOIN tariff_price_components pc ON pc.tariff_id = ct.tariff_id
                                                    AND pc.type = 'ENERGY'
                    WHERE e.location_id = l.id) AS min_energy_price,
                  (SELECT MAX(pc.price) FROM evses e
                     JOIN connectors c ON c.evse_id = e.id
                     JOIN connector_tariffs ct ON ct.evse_id = c.evse_id
                                              AND ct.connector_index = c.connector_index
                     JOIN tariff_price_components pc ON pc.tariff_id = ct.tariff_id
                                                    AND pc.type = 'ENERGY'
                    WHERE e.location_id = l.id) AS max_energy_price
           FROM locations l"""
    )
    return ok([clean(r) for r in rows], points=len(rows))

@app.get("/api/tariffs")
def list_tariffs():
    limit, offset = paging()
    total = query("SELECT COUNT(*) AS n FROM tariffs")[0]["n"]
    rows = query(
        """SELECT t.id, t.party_id, t.country_code, t.currency, t.type,
                  t.tax_included, t.start_date_time,
                  MIN(pc.price) AS min_energy_price,
                  MAX(pc.price) AS max_energy_price
           FROM tariffs t
           LEFT JOIN tariff_price_components pc
                  ON pc.tariff_id = t.id AND pc.type = 'ENERGY'
           GROUP BY t.id, t.party_id, t.country_code, t.currency, t.type,
                    t.tax_included, t.start_date_time
           ORDER BY t.id
           LIMIT %s OFFSET %s""",
        [limit, offset],
    )
    return ok([clean(r) for r in rows], total=total, limit=limit, offset=offset)

@app.get("/api/tariffs/<tariff_id>")
def get_tariff(tariff_id):
    rows = query(
        """SELECT id, party_id, country_code, currency, type, tax_included,
                  start_date_time, last_updated
           FROM tariffs WHERE id = %s""",
        (tariff_id,),
    )
    if not rows:
        raise ApiError(404, f"tariff '{tariff_id}' not found")

    tariff = clean(rows[0])
    elements = query(
        """SELECT element_index, start_time, end_time
           FROM tariff_elements WHERE tariff_id = %s ORDER BY element_index""",
        (tariff_id,),
    )
    components = query(
        """SELECT element_index, component_index, type, price, vat, step_size
           FROM tariff_price_components WHERE tariff_id = %s
           ORDER BY element_index, component_index""",
        (tariff_id,),
    )

    # Attach each price component to its element, so the response is nested.
    by_element = {e["element_index"]: {**clean(e), "price_components": []} for e in elements}
    for c in components:
        by_element[c["element_index"]]["price_components"].append(clean(c))
    tariff["elements"] = [by_element[k] for k in sorted(by_element)]
    return ok(tariff)

if __name__ == "__main__":
    app.run(debug=True, port=5000)


