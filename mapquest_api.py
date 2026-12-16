"""
mapquest_api.py - Everything that talks to the MapQuest Directions API.

Owner: Jarrel (Feature F2 - API options and backend)
Route map (build_map_url, get_map): Justine (Feature F7)

This file builds the request URL, sends it, and returns the JSON reply.
It does NOT print or show anything; app.py turns the reply into JSON
for the web page.
"""

import urllib.parse

import requests

from config import API_KEY, MAIN_API, MAP_MARGIN, MAP_SIZE, STATIC_MAP_API


def build_url(orig, dest, unit="k", route_type="fastest", avoids=None, stops=None):
    """Build the full request URL for a trip from orig to dest.

    Args:
        orig (str): starting location, e.g. "Washington, D.C."
        dest (str): destination, e.g. "Baltimore, Md"
        unit (str): "k" for kilometers or "m" for miles
        route_type (str): "fastest", "shortest", "pedestrian" or "bicycle"
        avoids (list): road types to avoid, e.g. ["Toll Road", "Limited Access"]
        stops (list): places to pass through between orig and dest, in order (F6).
            MapQuest takes every stop as an extra "to", so the trip
            Manila > Makati > Pasig is sent as from=Manila&to=Makati&to=Pasig.

    Returns:
        str: the URL to send to MapQuest.
    """
    # The stops come first and the destination last, so MapQuest visits them in order.
    destinations = list(stops or []) + [dest]
    # fullShape=true returns every point of the route line, for the interactive map (TKT-523).
    params = {"key": API_KEY, "from": orig, "to": destinations,
              "unit": unit, "routeType": route_type, "fullShape": "true"}
    if avoids:
        params["avoids"] = avoids

    # doseq=True sends each item of a list as its own to=... or avoids=... parameter.
    return MAIN_API + urllib.parse.urlencode(params, doseq=True)


def get_route(orig, dest, unit="k", route_type="fastest", avoids=None, stops=None):
    """Ask MapQuest for directions, using the options described in build_url.

    Returns:
        tuple: (status_code, json_data, url)
            status_code (int): 0 = success, 401 = invalid API key, 402 = bad location,
                               611 = missing location, others = see MapQuest docs
            json_data (dict): the full JSON reply as a Python dictionary
            url (str): the URL that was requested
    """
    url = build_url(orig, dest, unit, route_type, avoids, stops)
    # timeout stops the app from hanging forever if the network is down.
    response = requests.get(url, timeout=15)
    # A rejected key gets a plain-text reply, not JSON, so report the HTTP code.
    if response.status_code != 200:
        return response.status_code, {}, url
    json_data = response.json()
    status = json_data["info"]["statuscode"]
    return status, json_data, url


def build_map_url(session_id, bounding_box):
    """Build the Static Map API URL that draws a route we already asked for.

    Args:
        session_id (str): route["sessionId"] from the directions reply. The map
            draws exactly that route, so it follows the route type and avoids.
        bounding_box (dict): route["boundingBox"], {"ul": {lat, lng}, "lr": {lat, lng}}.
            The map is zoomed to fit this box, so the whole path is visible.

    The URL holds the API key, so it is only used on the server (app.py
    sends the image to the browser, never the URL).
    """
    ul, lr = bounding_box["ul"], bounding_box["lr"]
    params = {
        "key": API_KEY,
        "session": session_id,
        "boundingBox": f"{ul['lat']},{ul['lng']},{lr['lat']},{lr['lng']}",
        "margin": MAP_MARGIN,
        "size": MAP_SIZE,
    }
    return STATIC_MAP_API + urllib.parse.urlencode(params)


def get_map(session_id, bounding_box):
    """Ask MapQuest for a picture of a route (see build_map_url for the arguments).

    Returns:
        tuple: (ok, image_bytes, content_type)
            ok (bool): True only if MapQuest sent back an image
            image_bytes (bytes): the image, or b"" when ok is False
            content_type (str): e.g. "image/jpeg", or "" when ok is False
    """
    response = requests.get(build_map_url(session_id, bounding_box), timeout=15)
    content_type = response.headers.get("Content-Type", "")
    if response.status_code != 200 or not content_type.startswith("image/"):
        return False, b"", ""
    return True, response.content, content_type
