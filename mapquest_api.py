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


def build_url(orig, dest, unit="k", route_type="fastest", avoids=None):
    """Build the full request URL for a trip from orig to dest.

    Args:
        orig (str): starting location, e.g. "Washington, D.C."
        dest (str): destination, e.g. "Baltimore, Md"
        unit (str): "k" for kilometers or "m" for miles
        route_type (str): "fastest", "shortest", "pedestrian" or "bicycle"
        avoids (list): road types to avoid, e.g. ["Toll Road", "Limited Access"]

    Returns:
        str: the URL to send to MapQuest.
    """
    params = {"key": API_KEY, "from": orig, "to": dest,
              "unit": unit, "routeType": route_type}
    if avoids:
        params["avoids"] = avoids

    # doseq=True sends each item of a list as its own avoids=... parameter.
    return MAIN_API + urllib.parse.urlencode(params, doseq=True)


def safe_url(url):
    """Return the URL with the API key hidden, so it is safe to print or screenshot."""
    if API_KEY:
        return url.replace(API_KEY, "****")
    return url


def get_route(orig, dest, unit="k", route_type="fastest", avoids=None):
    """Ask MapQuest for directions, using the options described in build_url.

    Returns:
        tuple: (status_code, json_data, url)
            status_code (int): 0 = success, 401 = invalid API key, 402 = bad location,
                               611 = missing location, others = see MapQuest docs
            json_data (dict): the full JSON reply as a Python dictionary
            url (str): the URL that was requested
    """
    url = build_url(orig, dest, unit, route_type, avoids)
    # timeout stops the app from hanging forever if the network is down.
    response = requests.get(url, timeout=15)
    # A rejected key gets a plain-text reply, not JSON, so report the HTTP code.
    if response.status_code != 200:
        return response.status_code, {}, url
    json_data = response.json()
    status = json_data["info"]["statuscode"]
    return status, json_data, url
