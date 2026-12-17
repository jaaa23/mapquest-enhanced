"""app.py - The Flask web server. START HERE."""

import logging

import requests
from flask import Flask, Response, jsonify, render_template, request

import insights
import webex_api
from config import API_KEY
from mapquest_api import get_map, get_route

log = logging.getLogger(__name__)

MILES_TO_KM = 1.609

ALLOWED_UNITS = ("k", "m")
ALLOWED_TYPES = ("fastest", "shortest", "pedestrian", "bicycle")
ALLOWED_AVOIDS = ("Toll Road", "Limited Access")

MAX_STOPS = 3

MAX_SHAPE_POINTS = 2000

app = Flask(__name__)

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
    """Get directions for the form the browser sent."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    orig = str(data.get("orig") or "").strip()
    dest = str(data.get("dest") or "").strip()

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
    insights.save_trip(orig, dest, route)
    reply = build_reply(orig, dest, route, data, unit, stops)

    webex_sent = False
    try:
        webex_sent = webex_api.send_trip_summary(reply["summary"]) is True
    except Exception as error:
        log.warning("Webex summary failed: %s", type(error).__name__)
    reply["webexSent"] = webex_sent

    return jsonify(reply)


@app.post("/api/compare")
def compare():
    """Compare the fastest and the shortest route for the same trip (TKT-505)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    orig = str(data.get("orig") or "").strip()
    dest = str(data.get("dest") or "").strip()
    if not orig or not dest:
        return error_reply(611, STATUS_MESSAGES[611], 400)

    stops, stops_problem = read_stops(data)
    if stops_problem:
        return error_reply(None, stops_problem, 400)

    unit, _route_type, avoids = read_options(data)
    reply = {"ok": True}
    for route_type in ("fastest", "shortest"):
        try:
            status, json_data, _url = get_route(orig, dest, unit, route_type, avoids, stops)
        except requests.exceptions.RequestException:
            return error_reply(None, "Could not reach MapQuest. Check your internet connection.", 502)
        if status != 0:
            message = STATUS_MESSAGES.get(status, f"MapQuest returned status code {status}.")
            return error_reply(status, message, 400)
        reply[route_type] = route_numbers(json_data["route"], unit, data)

    return jsonify(reply)


@app.get("/api/map")
def route_map():
    """Return a picture of the route (F7, owner: Justine)."""
    orig = request.args.get("orig", "").strip()
    dest = request.args.get("dest", "").strip()
    if not orig or not dest:
        return error_reply(611, STATUS_MESSAGES[611], 400)

    stops, stops_problem = read_stops({"stops": request.args.getlist("stops")})
    if stops_problem:
        return error_reply(None, stops_problem, 400)

    options = {"routeType": request.args.get("routeType"), "avoids": request.args.getlist("avoids")}
    _unit, route_type, avoids = read_options(options)
    try:
        status, json_data, _url = get_route(orig, dest, "k", route_type, avoids, stops)
        route = json_data.get("route", {}) if status == 0 else {}
        if "sessionId" not in route or "boundingBox" not in route:
            return error_reply(status, "MapQuest could not find this route for the map.", 502)
        ok, image, content_type = get_map(route["sessionId"], route["boundingBox"])
    except requests.exceptions.RequestException:
        return error_reply(None, "Could not reach MapQuest for the map.", 502)
    if not ok:
        return error_reply(None, "MapQuest could not draw a map for this route.", 502)

    return Response(image, content_type=content_type)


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
    """Return (unit, route_type, avoids) from the form, keeping only allowed values."""
    unit = data.get("unit") if data.get("unit") in ALLOWED_UNITS else "k"
    route_type = data.get("routeType") if data.get("routeType") in ALLOWED_TYPES else "fastest"
    avoids = data.get("avoids")
    avoids = [a for a in avoids if a in ALLOWED_AVOIDS] if isinstance(avoids, list) else []
    return unit, route_type, avoids


def read_stops(data):
    """Return (stops, problem) for the optional "stops" list (F6)."""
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
    return {
        "ok": True,
        "summary": {
            "from": orig,
            "stops": list(stops or []),
            "to": dest,
            **route_numbers(route, unit, data),
            "arrival": insights.arrival_time(route),
        },
        "warnings": insights.road_warnings(route),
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
        "map": build_map_data(orig, dest, route, stops),
    }


def route_numbers(route, unit, data):
    """Return the distance, duration and fuel estimates of one MapQuest route."""
    unit_label = "km" if unit == "k" else "mi"

    distance = round(route["distance"], 2)
    distance_km = distance if unit_label == "km" else distance * MILES_TO_KM
    km_per_liter = to_number(data.get("kmPerLiter"))
    fuel_price = to_number(data.get("fuelPrice"))

    return {
        "distance": distance,
        "unit": unit_label,
        "duration": route["formattedTime"],
        "fuelLiters": insights.fuel_liters(distance_km, km_per_liter),
        "fuelCost": insights.fuel_cost(distance_km, km_per_liter, fuel_price),
    }


def build_map_data(orig, dest, route, stops=None):
    """Return {"shape", "points"} for the interactive map (TKT-523)."""
    flat = (route.get("shape") or {}).get("shapePoints") or []
    shape = [[lat, lng] for lat, lng in zip(flat[::2], flat[1::2])]
    if not shape:
        return {"shape": [], "points": []}

    stops = list(stops or [])
    names = [orig, *stops, dest]
    labels = ["Start", *(f"Stop {i}" for i in range(1, len(stops) + 1)), "Destination"]
    locations = route.get("locations") or []
    if len(locations) != len(names):
        locations = []

    points = []
    for label, name, location in zip(labels, names, locations):
        lat_lng = location.get("latLng") or {}
        if "lat" in lat_lng and "lng" in lat_lng:
            points.append({"label": label, "name": name,
                           "lat": lat_lng["lat"], "lng": lat_lng["lng"]})
    return {"shape": thin_shape(shape), "points": points}


def thin_shape(shape, limit=MAX_SHAPE_POINTS):
    """Return at most limit evenly spaced points, always keeping the first and the last."""
    if len(shape) <= limit:
        return shape
    step = (len(shape) - 1) / (limit - 1)
    return [shape[round(i * step)] for i in range(limit)]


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
