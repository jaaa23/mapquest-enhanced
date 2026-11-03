"""
insights.py - Extra trip information computed from the API reply.

Owner: Member 4 (Feature F4 - trip insights)

Each function below is a placeholder that returns an "empty" value, so the
app already runs before F4 is finished. Replace each body with real code.
"""


def road_warnings(route):
    """Return a list of warnings about the route, e.g. ["Toll roads", "Ferry"].

    Hint: the route dict has True/False keys such as hasTollRoad, hasHighway,
    hasBridge, hasTunnel, hasFerry, hasCountryCross, hasSeasonalClosure.
    """
    # TODO (F4, Member 4)
    return []


def arrival_time(route):
    """Return the estimated arrival time as a string like "3:45 PM", or None.

    Hint: route["realTime"] (or route["time"]) is the trip length in seconds.
    Use datetime.now() + timedelta(seconds=...).
    """
    # TODO (F4, Member 4)
    return None


def fuel_cost(route, price_per_liter):
    """Return the estimated fuel cost (same currency as price_per_liter), or None.

    Hint: route["fuelUsed"] is in US gallons. liters = gallons * GALLON_TO_LITER
    (from config.py). cost = liters * price_per_liter.
    """
    # TODO (F4, Member 4)
    return None


def save_trip(orig, dest, route, filename="trip_history.csv"):
    """Append one trip to a CSV file so the user can view past searches.

    Hint: use the csv module, open(filename, "a", newline=""), and write
    date/time, orig, dest, distance, formattedTime.
    """
    # TODO (F4, Member 4)
    pass
