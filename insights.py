"""
insights.py - Extra trip information computed from the API reply.

Owner: Angelo (Feature F4 - trip insights)

The helpers in this module estimate fuel information, summarize route
warnings, and persist recent trips for the history endpoint.
"""

import csv
import math
import os
from datetime import datetime, timedelta

HISTORY_FILE = "trip_history.csv"

ROAD_WARNING_FLAGS = (
    ("hasTollRoad", "Toll roads"),
    ("hasHighway", "Highways"),
    ("hasBridge", "Bridges"),
    ("hasTunnel", "Tunnels"),
    ("hasFerry", "Ferries"),
    ("hasCountryCross", "Crosses a country border"),
    ("hasSeasonalClosure", "Seasonal closures"),
)

HISTORY_FIELDS = ("date", "from", "to", "distance", "duration")


def road_warnings(route):
    """Return user-friendly warnings for road features present on a route."""
    return [label for flag, label in ROAD_WARNING_FLAGS if route.get(flag) is True]


def arrival_time(route):
    """Return the estimated local arrival time, or None for invalid route time."""
    seconds = _positive_or_zero_number(route.get("realTime"))
    if seconds is None:
        seconds = _positive_or_zero_number(route.get("time"))
    if seconds is None:
        return None
    return (datetime.now() + timedelta(seconds=seconds)).strftime("%I:%M %p")


def fuel_liters(distance_km, km_per_liter):
    """Estimate fuel used in liters, rounded to two decimals."""
    distance = _positive_or_zero_number(distance_km)
    efficiency = _positive_number(km_per_liter)
    if distance is None or efficiency is None:
        return None
    return round(distance / efficiency, 2)


def fuel_cost(distance_km, km_per_liter, price_per_liter):
    """Estimate the fuel cost in pesos, rounded to two decimals."""
    price = _positive_number(price_per_liter)
    liters = fuel_liters(distance_km, km_per_liter)
    if liters is None or price is None:
        return None
    return round(liters * price, 2)


def save_trip(orig, dest, route):
    """Append a successful trip to the CSV history file."""
    file_exists = os.path.isfile(HISTORY_FILE) and os.path.getsize(HISTORY_FILE) > 0
    with open(HISTORY_FILE, "a", newline="", encoding="utf-8") as history_file:
        writer = csv.DictWriter(history_file, fieldnames=HISTORY_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "from": orig,
            "to": dest,
            "distance": round(float(route["distance"]), 2),
            "duration": route["formattedTime"],
        })


def load_history(limit=5):
    """Return recent saved trips, newest first."""
    if limit <= 0 or not os.path.isfile(HISTORY_FILE):
        return []

    with open(HISTORY_FILE, "r", newline="", encoding="utf-8") as history_file:
        trips = list(csv.DictReader(history_file))

    recent_trips = []
    for trip in reversed(trips):
        distance = trip.get("distance", "")
        try:
            distance = float(distance)
        except (TypeError, ValueError):
            pass
        recent_trips.append({
            "date": trip.get("date", ""),
            "from": trip.get("from", ""),
            "to": trip.get("to", ""),
            "distance": distance,
            "duration": trip.get("duration", ""),
        })
        if len(recent_trips) == limit:
            break
    return recent_trips


def clear_history():
    """Delete all saved trips. Raises OSError if the file can't be deleted."""
    if os.path.isfile(HISTORY_FILE):
        os.remove(HISTORY_FILE)


def _positive_number(value):
    number = _positive_or_zero_number(value)
    return number if number is not None and number > 0 else None


def _positive_or_zero_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number >= 0 else None
