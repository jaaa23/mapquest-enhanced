"""
app.py - The Flask web server. START HERE.

Owner: Jarrel (Feature F2 - API options and backend)

Run:    py app.py          (Windows)   or   python3 app.py   (Mac/Linux)
Open:   http://localhost:5000
Stop:   Ctrl+C in the terminal

How the pieces fit together:
    Browser (templates/index.html + static/css + static/js)
        |  JavaScript sends the form as JSON to  POST /api/directions
        v
    app.py (this file)  ->  mapquest_api.py  ->  MapQuest Directions API
        |                ->  insights.py      (warnings, arrival time, fuel cost, history)
        |                ->  webex_api.py     ->  Webex Messages API  (trip summary, F9)
        v
    JSON reply  ->  static/js/results.js draws it on the page

The JSON formats are written out in README.md ("API contract").
Keep them the same, or tell the whole team before changing them.
"""

import logging

import requests
from flask import Flask, jsonify, render_template, request

import insights
import webex_api
from config import API_KEY
from mapquest_api import get_route

log = logging.getLogger(__name__)

MILES_TO_KM = 1.609

# The only option values we send to MapQuest.
ALLOWED_UNITS = ("k", "m")
ALLOWED_TYPES = ("fastest", "shortest", "pedestrian", "bicycle")
ALLOWED_AVOIDS = ("Toll Road", "Limited Access")

# Most stops allowed between the start and the destination (F6).
MAX_STOPS = 3

app = Flask(__name__)

# Friendly messages for MapQuest status codes.
STATUS_MESSAGES = {
    401: "MapQuest rejected the API key. Check MAPQUEST_KEY in your .env file.",
    402: "We couldn't find a route. Check the spelling of both locations.",
    611: "Please enter both a starting location and a destination.",
}


@app.route("/")
def index():
    """Serve the web page."""
    return render_template("index.html")


@app.post("/api/directions")
def directions():
    """Get directions for the form the browser sent.

    Expects JSON: {"orig", "dest", "stops", "unit", "routeType", "avoids",
                   "kmPerLiter", "fuelPrice"}   ("stops" is optional)
    Returns JSON: see README.md, "API contract".
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    orig = str(data.get("orig") or "").strip()
    dest = str(data.get("dest") or "").strip()

    # Server-side check: never trust the browser alone.
    if not orig or not dest:
        return error_reply(611, STATUS_MESSAGES[611], 400)

    stops, stops_problem = read_stops(data)
    if stops_problem:
        return error_reply(None, stops_problem, 400)

    unit, route_type, avoids = read_options(data)
    try:
        status, json_data, _url = get_route(orig, dest, unit, route_type, avoids, stops)
    except requests.exceptions.RequestException:
        return error_reply(None, "Could not reach MapQuest. Check your internet connection.", 502)

    if status != 0:
        message = STATUS_MESSAGES.get(status, f"MapQuest returned status code {status}.")
        return error_reply(status, message, 400)

    route = json_data["route"]
    # History keeps only the start and the destination, not the stops.
    insights.save_trip(orig, dest, route)
    reply = build_reply(orig, dest, route, data, unit, stops)

    # F9: post the trip to the team's Webex room. send_trip_summary never raises,
    # but this second safety net makes sure a Webex bug can never break directions.
    try:
        webex_api.send_trip_summary(reply["summary"])
    except Exception as error:
        log.warning("Webex summary failed: %s", type(error).__name__)

    return jsonify(reply)


@app.get("/api/history")
def history():
    """Return the most recent saved trips (newest first)."""
    return jsonify({"trips": insights.load_history()})


@app.delete("/api/history")
def clear_history():
    """Delete all saved trips."""
    try:
        insights.clear_history()
    except OSError:
        message = "Could not clear the trips. Close trip_history.csv if it is open in another program."
        return error_reply(None, message, 500)
    return jsonify({"ok": True})


def read_options(data):
    """Return (unit, route_type, avoids) from the form, keeping only allowed values.

    A missing or unknown unit or route type falls back to the default.
    """
    unit = data.get("unit") if data.get("unit") in ALLOWED_UNITS else "k"
    route_type = data.get("routeType") if data.get("routeType") in ALLOWED_TYPES else "fastest"
    avoids = data.get("avoids")
    avoids = [a for a in avoids if a in ALLOWED_AVOIDS] if isinstance(avoids, list) else []
    return unit, route_type, avoids


def read_stops(data):
    """Return (stops, problem) for the optional "stops" list (F6).

    Blank stops are dropped, so an empty "Add stop" box is simply ignored.
    problem is None when the stops are fine, or a message for a 400 reply.
    """
    stops = data.get("stops")
    if stops is None:
        return [], None
    if not isinstance(stops, list):
        return [], "Stops must be sent as a list of places."
    cleaned = [str(stop).strip() for stop in stops if stop is not None]
    cleaned = [stop for stop in cleaned if stop]
    if len(cleaned) > MAX_STOPS:
        return [], f"You can add up to {MAX_STOPS} stops. Please remove one."
    return cleaned, None


def build_reply(orig, dest, route, data, unit, stops=None):
    """Turn MapQuest's big JSON into the small JSON our page needs."""
    # MapQuest already returns distances in the unit we asked for.
    unit_label = "km" if unit == "k" else "mi"

    distance = round(route["distance"], 2)
    # MapQuest no longer returns fuelUsed, so fuel is estimated from the
    # distance in km and the car's fuel efficiency the user typed in.
    distance_km = distance if unit_label == "km" else distance * MILES_TO_KM
    km_per_liter = to_number(data.get("kmPerLiter"))
    fuel_price = to_number(data.get("fuelPrice"))

    return {
        "ok": True,
        "summary": {
            "from": orig,
            "stops": list(stops or []),
            "to": dest,
            "duration": route["formattedTime"],
            "distance": distance,
            "unit": unit_label,
            "fuelLiters": insights.fuel_liters(distance_km, km_per_liter),
            "fuelCost": insights.fuel_cost(distance_km, km_per_liter, fuel_price),
            "arrival": insights.arrival_time(route),
        },
        "warnings": insights.road_warnings(route),
        # A trip with stops has one leg per part (start > stop 1 > ... > destination),
        # so the steps of every leg are joined into one numbered list.
        "steps": [
            {
                "n": i,
                "narrative": m["narrative"],
                "distance": round(m["distance"], 2),
            }
            for i, m in enumerate(
                (m for leg in route.get("legs", []) for m in leg.get("maneuvers", [])),
                start=1,
            )
        ],
    }


def to_number(value):
    """Turn a form value into a positive float, or None if blank or invalid."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def error_reply(status, message, http_code):
    """Build an error reply the page can show in its red error box."""
    return jsonify({"ok": False, "status": status, "message": message}), http_code


if __name__ == "__main__":
    if not API_KEY:
        print("No API key found. Copy .env.example to .env and paste your MapQuest key.")
    else:
        print("Open http://localhost:5000 in your browser. Press Ctrl+C to stop.")
        app.run(debug=True)
