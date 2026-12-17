"""mapquest_api.py - Everything that talks to the MapQuest Directions API."""

import urllib.parse

import requests

from config import API_KEY, MAIN_API, MAP_MARGIN, MAP_SIZE, STATIC_MAP_API


def build_url(orig, dest, unit="k", route_type="fastest", avoids=None, stops=None):
    """Build the full request URL for a trip from orig to dest."""
    destinations = list(stops or []) + [dest]
    params = {"key": API_KEY, "from": orig, "to": destinations,
              "unit": unit, "routeType": route_type, "fullShape": "true"}
    if avoids:
        params["avoids"] = avoids

    return MAIN_API + urllib.parse.urlencode(params, doseq=True)


def get_route(orig, dest, unit="k", route_type="fastest", avoids=None, stops=None):
    """Ask MapQuest for directions, using the options described in build_url."""
    url = build_url(orig, dest, unit, route_type, avoids, stops)
    response = requests.get(url, timeout=15)
    if response.status_code != 200:
        return response.status_code, {}, url
    json_data = response.json()
    status = json_data["info"]["statuscode"]
    return status, json_data, url


def build_map_url(session_id, bounding_box):
    """Build the Static Map API URL that draws a route we already asked for."""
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
    """Ask MapQuest for a picture of a route (see build_map_url for the arguments)."""
    response = requests.get(build_map_url(session_id, bounding_box), timeout=15)
    content_type = response.headers.get("Content-Type", "")
    if response.status_code != 200 or not content_type.startswith("image/"):
        return False, b"", ""
    return True, response.content, content_type
