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
        v
    JSON reply  ->  static/js/results.js draws it on the page

The JSON formats are written out in README.md ("API contract").
Keep them the same, or tell the whole team before changing them.
"""

import requests
from flask import Flask, jsonify, render_template, request

import insights
from config import API_KEY
from mapquest_api import get_route

MILES_TO_KM = 1.609

app = Flask(__name__)

# Friendly messages for MapQuest status codes.
STATUS_MESSAGES = {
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

    Expects JSON: {"orig", "dest", "unit", "routeType", "avoids", "kmPerLiter", "fuelPrice"}
    Returns JSON: see README.md, "API contract".
    """
    data = request.get_json(silent=True) or {}
    orig = str(data.get("orig", "")).strip()
    dest = str(data.get("dest", "")).strip()

    # Server-side check: never trust the browser alone.
    if not orig or not dest:
        return error_reply(611, STATUS_MESSAGES[611], 400)

    # TODO (F2, Jarrel): read the user's options and pass them on:
    #   unit = data.get("unit", "k")               -> "k" or "m" (validate it!)
    #   route_type = data.get("routeType", "fastest")
    #   avoids = data.get("avoids") or []          -> e.g. ["Toll Road", "Limited Access"]
    #   status, json_data, url = get_route(orig, dest, unit, route_type, avoids)
    try:
        status, json_data, _url = get_route(orig, dest)
    except requests.exceptions.RequestException:
        return error_reply(None, "Could not reach MapQuest. Check your internet connection.", 502)

    if status != 0:
        message = STATUS_MESSAGES.get(status, f"MapQuest returned status code {status}.")
        return error_reply(status, message, 400)

    route = json_data["route"]
    insights.save_trip(orig, dest, route)
    return jsonify(build_reply(orig, dest, route, data))


@app.get("/api/history")
def history():
    """Return the most recent saved trips (newest first)."""
    return jsonify({"trips": insights.load_history()})


def build_reply(orig, dest, route, data):
    """Turn MapQuest's big JSON into the small JSON our page needs."""
    # TODO (F2, Jarrel): once unit=k / unit=m is sent to MapQuest, the distances
    # already come back in that unit. Remove the * 1.61 and set unit_label
    # to "km" or "mi" from the user's choice.
    factor, unit_label = MILES_TO_KM, "km"

    distance = round(route["distance"] * factor, 2)
    # MapQuest no longer returns fuelUsed, so fuel is estimated from the
    # distance in km and the car's fuel efficiency the user typed in.
    distance_km = distance if unit_label == "km" else distance * MILES_TO_KM
    km_per_liter = to_number(data.get("kmPerLiter"))
    fuel_price = to_number(data.get("fuelPrice"))

    return {
        "ok": True,
        "summary": {
            "from": orig,
            "to": dest,
            "duration": route["formattedTime"],
            "distance": distance,
            "unit": unit_label,
            "fuelLiters": insights.fuel_liters(distance_km, km_per_liter),
            "fuelCost": insights.fuel_cost(distance_km, km_per_liter, fuel_price),
            "arrival": insights.arrival_time(route),
        },
        "warnings": insights.road_warnings(route),
        "steps": [
            {
                "n": i,
                "narrative": m["narrative"],
                "distance": round(m["distance"] * factor, 2),
            }
            for i, m in enumerate(route["legs"][0]["maneuvers"], start=1)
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
