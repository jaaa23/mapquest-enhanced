"""Tests for POST /api/compare (TKT-505: fastest vs shortest route).

MapQuest is mocked, so these tests need no API key and no internet.
"""

import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import requests

import app
import insights

FASTEST_ROUTE = {"distance": 20, "formattedTime": "00:25:00", "realTime": 1500}
SHORTEST_ROUTE = {"distance": 15, "formattedTime": "00:40:00", "realTime": 2400}


def fake_get_route(orig, dest, unit, route_type, avoids, stops):
    """Answer like MapQuest: a different route for each route type."""
    route = FASTEST_ROUTE if route_type == "fastest" else SHORTEST_ROUTE
    return 0, {"route": dict(route)}, ""


class CompareEndpointTests(unittest.TestCase):
    def setUp(self):
        # Never post to the real Webex room, and keep the real history file untouched.
        self.send_summary = MagicMock(return_value=False)
        webex_patch = patch.object(app.webex_api, "send_trip_summary", self.send_summary)
        webex_patch.start()
        self.addCleanup(webex_patch.stop)

        history_directory = tempfile.TemporaryDirectory()
        self.addCleanup(history_directory.cleanup)
        history_patch = patch.object(
            insights, "HISTORY_FILE", os.path.join(history_directory.name, "trip_history.csv")
        )
        history_patch.start()
        self.addCleanup(history_patch.stop)

        app.app.config.update(TESTING=True)
        self.client = app.app.test_client()

    def test_asks_mapquest_for_both_route_types_with_the_same_options(self):
        with patch.object(app, "get_route", side_effect=fake_get_route) as get_route:
            response = self.client.post("/api/compare", json={
                "orig": "Manila", "dest": "Pasig", "stops": ["Makati"],
                "unit": "m", "routeType": "bicycle", "avoids": ["Toll Road"],
            })

        self.assertEqual(response.status_code, 200)
        calls = [c.args for c in get_route.call_args_list]
        self.assertEqual(calls, [
            ("Manila", "Pasig", "m", "fastest", ["Toll Road"], ["Makati"]),
            ("Manila", "Pasig", "m", "shortest", ["Toll Road"], ["Makati"]),
        ])

    def test_reply_has_the_numbers_of_each_route(self):
        with patch.object(app, "get_route", side_effect=fake_get_route):
            response = self.client.post("/api/compare", json={
                "orig": "Manila", "dest": "Pasig", "unit": "k",
                "kmPerLiter": "10", "fuelPrice": "65",
            })

        self.assertEqual(response.get_json(), {
            "ok": True,
            "fastest": {"distance": 20, "unit": "km", "duration": "00:25:00",
                        "fuelLiters": 2.0, "fuelCost": 130.0},
            "shortest": {"distance": 15, "unit": "km", "duration": "00:40:00",
                         "fuelLiters": 1.5, "fuelCost": 97.5},
        })

    def test_fuel_is_null_when_the_fuel_fields_are_blank(self):
        with patch.object(app, "get_route", side_effect=fake_get_route):
            reply = self.client.post("/api/compare", json={"orig": "Manila", "dest": "Pasig"}).get_json()

        for route_type in ("fastest", "shortest"):
            self.assertIsNone(reply[route_type]["fuelLiters"])
            self.assertIsNone(reply[route_type]["fuelCost"])

    def test_one_failed_route_returns_the_error_format(self):
        def shortest_fails(orig, dest, unit, route_type, avoids, stops):
            if route_type == "shortest":
                return 402, {}, ""
            return fake_get_route(orig, dest, unit, route_type, avoids, stops)

        with patch.object(app, "get_route", side_effect=shortest_fails):
            response = self.client.post("/api/compare", json={"orig": "Manila", "dest": "Nowhere"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {
            "ok": False, "status": 402, "message": app.STATUS_MESSAGES[402],
        })

    def test_network_error_returns_502(self):
        with patch.object(app, "get_route", side_effect=requests.exceptions.ConnectionError):
            response = self.client.post("/api/compare", json={"orig": "Manila", "dest": "Pasig"})

        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()["ok"])
        self.assertIsNone(response.get_json()["status"])

    def test_missing_location_returns_611_without_calling_mapquest(self):
        with patch.object(app, "get_route") as get_route:
            response = self.client.post("/api/compare", json={"orig": "Manila"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["status"], 611)
        get_route.assert_not_called()

    def test_too_many_stops_returns_400(self):
        with patch.object(app, "get_route") as get_route:
            response = self.client.post("/api/compare", json={
                "orig": "Manila", "dest": "Pasig", "stops": ["A", "B", "C", "D"],
            })

        self.assertEqual(response.status_code, 400)
        self.assertIsNone(response.get_json()["status"])
        get_route.assert_not_called()

    def test_no_history_saved_and_nothing_sent_to_webex(self):
        with patch.object(app, "get_route", side_effect=fake_get_route):
            self.client.post("/api/compare", json={"orig": "Manila", "dest": "Pasig"})

        self.assertEqual(self.client.get("/api/history").get_json()["trips"], [])
        self.send_summary.assert_not_called()


if __name__ == "__main__":
    unittest.main()
