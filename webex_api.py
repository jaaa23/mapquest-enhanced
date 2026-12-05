"""
webex_api.py - Posts a short trip summary to the team's Webex room.

Owner: Jarrel (F9)

app.py calls send_trip_summary() after every successful route. This file
turns the summary into a Markdown message and posts it with the Webex
Messages API. It never raises: if Webex is not set up or can't be reached,
it returns False and the directions still work.
"""

import logging

import requests

from config import WEBEX_ROOM_ID, WEBEX_TOKEN

WEBEX_MESSAGES_URL = "https://webexapis.com/v1/messages"

log = logging.getLogger(__name__)


def format_trip_message(summary):
    """Turn the "summary" part of the directions reply into a Markdown message.

    Args:
        summary (dict): {"from", "stops", "to", "distance", "unit", "duration",
                         "arrival", "fuelLiters", "fuelCost"}.
                         stops is the list of place names from app.read_stops
                         (F6), in order; it may be empty or missing.
                         arrival, fuelLiters and fuelCost may be None.

    Returns:
        str: for example
            **Trip summary** · Manila → Makati → Pasig
            Distance: 12.3 km · Time: 00:35:10 · Arrive: 03:45 PM
            Fuel: 1.03 L (₱66.95)
    """
    places = [summary["from"], *(summary.get("stops") or []), summary["to"]]
    lines = ["**Trip summary** · " + " → ".join(places)]

    details = f"Distance: {summary['distance']} {summary['unit']} · Time: {summary['duration']}"
    if summary.get("arrival") is not None:
        details += f" · Arrive: {summary['arrival']}"
    lines.append(details)

    if summary.get("fuelLiters") is not None:
        fuel = f"Fuel: {summary['fuelLiters']} L"
        if summary.get("fuelCost") is not None:
            fuel += f" (₱{summary['fuelCost']})"
        lines.append(fuel)

    return "\n".join(lines)


def post_message(markdown):
    """Post a Markdown message to the Webex room in WEBEX_ROOM_ID.

    Returns:
        bool: True only if Webex answered HTTP 200.
    """
    # Synchronous on purpose (timeout=5); a background thread is a possible future improvement.
    response = requests.post(
        WEBEX_MESSAGES_URL,
        headers={"Authorization": f"Bearer {WEBEX_TOKEN}"},
        json={"roomId": WEBEX_ROOM_ID, "markdown": markdown},
        timeout=5,
    )
    if response.status_code != 200:
        log.warning("Webex message not posted: HTTP %s", response.status_code)
        return False
    return True


def send_trip_summary(summary):
    """Format the trip summary and post it to Webex. Never raises.

    Returns:
        bool: True if the message was posted. False if WEBEX_TOKEN or
              WEBEX_ROOM_ID is empty (no network call is made, as in CI),
              or if posting failed.
    """
    if not WEBEX_TOKEN or not WEBEX_ROOM_ID:
        return False
    try:
        return post_message(format_trip_message(summary))
    except requests.exceptions.RequestException as error:
        # Only the class name: the full error text could include request details.
        log.warning("Could not reach Webex: %s", type(error).__name__)
        return False
