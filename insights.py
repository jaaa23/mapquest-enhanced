"""
insights.py - Extra trip information computed from the API reply.

Owner: Angelo (Feature F4 - trip insights)

Each function below is a placeholder that returns an "empty" value, so the
web app already runs before F4 is finished. Replace each body with real code.
app.py calls these functions and sends their results to the page.
"""

HISTORY_FILE = "trip_history.csv"


def road_warnings(route):
    """Return a list of warnings about the route, e.g. ["Toll roads", "Ferry"].

    Hint: the route dict has True/False keys such as hasTollRoad, hasHighway,
    hasBridge, hasTunnel, hasFerry, hasCountryCross, hasSeasonalClosure.
    """
    # TODO (F4, Angelo)
    return []


def arrival_time(route):
    """Return the estimated arrival time as a string like "03:45 PM", or None.

    Hint: route["realTime"] (or route["time"]) is the trip length in seconds.
    Use datetime.now() + timedelta(seconds=...).
    """
    # TODO (F4, Angelo)
    return None


def fuel_liters(distance_km, km_per_liter):
    """Return the estimated fuel used in liters (rounded to 2 decimals), or None.

    MapQuest no longer returns fuelUsed, so we estimate it:
        liters = distance_km / km_per_liter
    app.py always passes the distance in km, whatever unit the user chose.
    km_per_liter is None when the user left it blank: return None then.
    """
    # TODO (F4, Angelo)
    return None


def fuel_cost(distance_km, km_per_liter, price_per_liter):
    """Return the estimated fuel cost in pesos (rounded to 2 decimals), or None.

        cost = fuel_liters(distance_km, km_per_liter) * price_per_liter
    Return None if either km_per_liter or price_per_liter is None.
    """
    # TODO (F4, Angelo)
    return None


def save_trip(orig, dest, route):
    """Append one trip to HISTORY_FILE so the user can view past searches.

    Hint: use the csv module, open(HISTORY_FILE, "a", newline=""), write a
    header row only when the file is new, then date/time, orig, dest,
    distance, formattedTime.
    """
    # TODO (F4, Angelo)
    pass


def load_history(limit=5):
    """Return the last `limit` trips, newest first, as a list of dicts:
    [{"date": "...", "from": "...", "to": "...", "distance": ..., "duration": "..."}]

    Hint: csv.DictReader, then reverse the list. Return [] if the file doesn't exist.
    """
    # TODO (F4, Angelo)
    return []
