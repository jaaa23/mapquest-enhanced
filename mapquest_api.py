"""
mapquest_api.py - Everything that talks to the MapQuest Directions API.

Owner: Jarrel (Feature F2 - API options and backend)

This file builds the request URL, sends it, and returns the JSON reply.
It does NOT print or show anything; app.py turns the reply into JSON
for the web page.
"""

import urllib.parse

import requests

from config import API_KEY, MAIN_API


def build_url(orig, dest):
    """Build the full request URL for a trip from orig to dest.

    Args:
        orig (str): starting location, e.g. "Washington, D.C."
        dest (str): destination, e.g. "Baltimore, Md"

    Returns:
        str: the URL to send to MapQuest.
    """
    params = {"key": API_KEY, "from": orig, "to": dest}

    # TODO (F2, Jarrel): add user options to params, for example
    #   params["unit"] = "k"            -> distances in kilometers
    #   params["routeType"] = "fastest" -> fastest / shortest / pedestrian / bicycle
    #   params["avoids"] = ["Toll Road", "Limited Access"]
    # When a value is a list, call urlencode(params, doseq=True).

    return MAIN_API + urllib.parse.urlencode(params)


def safe_url(url):
    """Return the URL with the API key hidden, so it is safe to print or screenshot."""
    if API_KEY:
        return url.replace(API_KEY, "****")
    return url


def get_route(orig, dest):
    """Ask MapQuest for directions.

    Returns:
        tuple: (status_code, json_data, url)
            status_code (int): 0 = success, 402 = bad location,
                               611 = missing location, others = see MapQuest docs
            json_data (dict): the full JSON reply as a Python dictionary
            url (str): the URL that was requested
    """
    url = build_url(orig, dest)
    # timeout stops the app from hanging forever if the network is down.
    json_data = requests.get(url, timeout=15).json()
    status = json_data["info"]["statuscode"]
    return status, json_data, url
