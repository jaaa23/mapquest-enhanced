"""webex_api.py - Posts a short trip summary to the team's Webex room."""

import logging

import requests

from config import WEBEX_ROOM_ID, WEBEX_TOKEN

WEBEX_MESSAGES_URL = "https://webexapis.com/v1/messages"

log = logging.getLogger(__name__)


def format_trip_message(summary):
    """Turn the "summary" part of the directions reply into a Markdown message."""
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
    """Post a Markdown message to the Webex room in WEBEX_ROOM_ID."""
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
    """Format the trip summary and post it to Webex. Never raises."""
    if not WEBEX_TOKEN or not WEBEX_ROOM_ID:
        return False
    try:
        return post_message(format_trip_message(summary))
    except requests.exceptions.RequestException as error:
        log.warning("Could not reach Webex: %s", type(error).__name__)
        return False
