"""Tests for the interactive map data in the directions reply (TKT-523).

MapQuest is mocked in every test, so they need no API key and no internet.
"""

import os
import tempfile
import unittest
import urllib.parse
from unittest.mock import MagicMock, Mock, patch

import app
import insights
import mapquest_api

# A flat MapQuest shape: lat, lng, lat, lng, ...
FLAT_SHAPE = [14.5995, 120.9842, 14.5547, 121.0244, 14.5764, 121.0851]
EMPTY_MAP = {"shape": [], "points": []}


def location(lat, lng):
    return {"latLng": {"lat": lat, "lng": lng}, "street": "Somewhere"}


def fake_route(**extra):
    """A small MapQuest-style route from Manila to Pasig; extra adds or replaces fields."""
    route = {
        "distance": 20,
        "formattedTime": "00:45:00",
        "realTime": 2700,
        "legs": [{"maneuvers": [{"narrative": "Continue ahead", "distance": 2}]}],
        "shape": {"shapePoints": FLAT_SHAPE},
        "locations": [location(14.5995, 120.9842), location(14.5764, 121.0851)],
    }
    route.update(extra)
    return route


def flat_shape(count):
    """A flat shape with count points: (0, 0.5), (1, 1.5), (2, 2.5), ..."""
    return [number for i in range(count) for number in (i, i + 0.5)]


class FullShapeUrlTests(unittest.TestCase):
    def test_url_asks_for_the_full_shape(self):
        url = mapquest_api.build_url("Manila", "Pasig")

        query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        self.assertEqual(query["fullShape"], ["true"])


class MapDataTests(unittest.TestCase):
    def setUp(self):
        # Never post to the real Webex room (F9), even if .env holds a real token.
        webex_patch = patch.object(app.webex_api, "send_trip_summary", MagicMock(return_value=False))
        webex_patch.start()
        self.addCleanup(webex_patch.stop)

        app.app.config.update(TESTING=True)
        self.client = app.app.test_client()
        self.history_directory = tempfile.TemporaryDirectory()
        history_path = os.path.join(self.history_directory.name, "trip_history.csv")
        history_patch = patch.object(insights, "HISTORY_FILE", history_path)
        history_patch.start()
        self.addCleanup(history_patch.stop)
        self.addCleanup(self.history_directory.cleanup)

    def post(self, route, stops=None):
        """POST /api/directions with MapQuest mocked; return the JSON reply."""
        with patch.object(app, "get_route", return_value=(0, {"route": route}, "")):
            response = self.client.post("/api/directions", json={
                "orig": "Manila", "dest": "Pasig", "stops": stops or [],
            })
        self.assertEqual(response.status_code, 200)
        reply = response.get_json()
        self.assertTrue(reply["ok"])
        return reply

    def test_flat_shape_becomes_lat_lng_pairs(self):
        reply = self.post(fake_route())

        self.assertEqual(reply["map"]["shape"],
                         [[14.5995, 120.9842], [14.5547, 121.0244], [14.5764, 121.0851]])

    def test_odd_length_shape_drops_the_unpaired_number(self):
        reply = self.post(fake_route(shape={"shapePoints": [1, 2, 3, 4, 5]}))

        self.assertEqual(reply["map"]["shape"], [[1, 2], [3, 4]])

    def test_points_without_stops_are_the_start_and_the_destination(self):
        reply = self.post(fake_route())

        self.assertEqual(reply["map"]["points"], [
            {"label": "Start", "name": "Manila", "lat": 14.5995, "lng": 120.9842},
            {"label": "Destination", "name": "Pasig", "lat": 14.5764, "lng": 121.0851},
        ])

    def test_points_include_the_stops_in_order(self):
        route = fake_route(locations=[location(1, 10), location(2, 20), location(3, 30), location(4, 40)])

        reply = self.post(route, stops=["Makati", "Taguig"])

        self.assertEqual(reply["map"]["points"], [
            {"label": "Start", "name": "Manila", "lat": 1, "lng": 10},
            {"label": "Stop 1", "name": "Makati", "lat": 2, "lng": 20},
            {"label": "Stop 2", "name": "Taguig", "lat": 3, "lng": 30},
            {"label": "Destination", "name": "Pasig", "lat": 4, "lng": 40},
        ])

    def test_location_without_coordinates_is_left_out_and_the_other_labels_stay(self):
        route = fake_route(locations=[location(1, 10), {"street": "Unknown"}, location(3, 30)])

        points = self.post(route, stops=["Makati"])["map"]["points"]

        self.assertEqual([(p["label"], p["name"]) for p in points],
                         [("Start", "Manila"), ("Destination", "Pasig")])

    def test_unexpected_number_of_locations_gives_no_points(self):
        reply = self.post(fake_route(), stops=["Makati"])  # 3 places, but only 2 locations

        self.assertEqual(reply["map"]["points"], [])
        self.assertEqual(len(reply["map"]["shape"]), 3)

    def test_missing_shape_gives_empty_lists_and_the_reply_is_still_ok(self):
        no_shape = fake_route()
        del no_shape["shape"]
        routes = (no_shape, fake_route(shape=None), fake_route(shape={}),
                  fake_route(shape={"shapePoints": []}))

        for route in routes:
            with self.subTest(shape=route.get("shape", "missing")):
                reply = self.post(route)

                self.assertEqual(reply["map"], EMPTY_MAP)
                self.assertEqual(reply["steps"][0]["narrative"], "Continue ahead")

    def test_long_shape_is_thinned_keeping_the_first_and_the_last_point(self):
        for count in (2001, 5000, 12345):
            with self.subTest(count=count):
                shape = self.post(fake_route(shape={"shapePoints": flat_shape(count)}))["map"]["shape"]

                self.assertEqual(len(shape), app.MAX_SHAPE_POINTS)
                self.assertEqual(shape[0], [0, 0.5])
                self.assertEqual(shape[-1], [count - 1, count - 0.5])
                lats = [lat for lat, _lng in shape]
                self.assertEqual(lats, sorted(set(lats)))  # in order, with no repeats

    def test_shape_at_the_limit_is_not_thinned(self):
        shape = self.post(fake_route(shape={"shapePoints": flat_shape(2000)}))["map"]["shape"]

        self.assertEqual(shape, [[i, i + 0.5] for i in range(2000)])

    def test_api_key_is_never_in_the_reply(self):
        # Mock one level lower, so the real URL with the key is built.
        mapquest_reply = Mock(status_code=200)
        mapquest_reply.json.return_value = {"info": {"statuscode": 0}, "route": fake_route()}
        with patch.object(mapquest_api, "API_KEY", "SECRET-TEST-KEY"), \
             patch.object(mapquest_api.requests, "get", return_value=mapquest_reply) as get:
            response = self.client.post("/api/directions", json={"orig": "Manila", "dest": "Pasig"})

        self.assertIn("SECRET-TEST-KEY", get.call_args.args[0])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["map"]["shape"]), 3)
        self.assertNotIn(b"SECRET-TEST-KEY", response.data)
        self.assertNotIn("SECRET-TEST-KEY", str(response.headers))


if __name__ == "__main__":
    unittest.main()
