"""Tests for multiple stops (F6, TKT-405).

get_route is mocked, so these need no API key and no internet.
"""

import os
import tempfile
import unittest
import urllib.parse
from unittest.mock import MagicMock, patch

import app
import insights
import mapquest_api


def fake_route(*legs):
    """A small MapQuest-style route with one leg per list of step narratives."""
    return {
        "distance": 20,
        "formattedTime": "00:45:00",
        "realTime": 2700,
        "legs": [
            {"maneuvers": [{"narrative": text, "distance": 1} for text in leg]}
            for leg in legs
        ],
    }


class BuildUrlStopsTests(unittest.TestCase):
    def test_stops_are_sent_as_extra_to_values_in_order_before_the_destination(self):
        url = mapquest_api.build_url("Manila", "Pasig", stops=["Makati", "Taguig"])

        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(query["from"], ["Manila"])
        self.assertEqual(query["to"], ["Makati", "Taguig", "Pasig"])

    def test_no_stops_sends_only_the_destination(self):
        url = mapquest_api.build_url("Manila", "Pasig")

        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(query["to"], ["Pasig"])


class DirectionsStopsTests(unittest.TestCase):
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

    def post(self, stops):
        return self.client.post("/api/directions", json={
            "orig": "Manila", "dest": "Pasig", "stops": stops,
        })

    def test_stops_reach_mapquest_in_order_and_appear_in_the_url(self):
        # Let build_url make the real URL so the test checks what MapQuest would receive.
        urls = []

        def fake_get_route(orig, dest, unit, route_type, avoids, stops):
            urls.append(mapquest_api.build_url(orig, dest, unit, route_type, avoids, stops))
            return 0, {"route": fake_route(["a"], ["b"], ["c"])}, urls[-1]

        with patch.object(app, "get_route", side_effect=fake_get_route):
            response = self.post(["Makati", "Taguig"])

        self.assertEqual(response.status_code, 200)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(urls[0]).query)
        self.assertEqual(query["to"], ["Makati", "Taguig", "Pasig"])
        self.assertEqual(response.get_json()["summary"]["stops"], ["Makati", "Taguig"])

    def test_empty_stops_are_dropped(self):
        with patch.object(app, "get_route",
                          return_value=(0, {"route": fake_route(["a"], ["b"])}, "")) as mock:
            response = self.post(["", "  Makati  ", "   ", None])

        self.assertEqual(response.status_code, 200)
        self.assertEqual(mock.call_args.args[5], ["Makati"])

    def test_four_stops_return_400_without_calling_mapquest(self):
        with patch.object(app, "get_route") as mock:
            response = self.post(["Makati", "Taguig", "Mandaluyong", "San Juan"])

        self.assertEqual(response.status_code, 400)
        reply = response.get_json()
        self.assertFalse(reply["ok"])
        self.assertIn("up to 3 stops", reply["message"])
        mock.assert_not_called()

    def test_three_stops_are_allowed(self):
        with patch.object(app, "get_route",
                          return_value=(0, {"route": fake_route(["a"])}, "")):
            response = self.post(["Makati", "Taguig", "Mandaluyong"])

        self.assertEqual(response.status_code, 200)

    def test_stops_that_are_not_a_list_return_400(self):
        with patch.object(app, "get_route") as mock:
            response = self.post("Makati")

        self.assertEqual(response.status_code, 400)
        mock.assert_not_called()

    def test_steps_from_every_leg_are_numbered_as_one_list(self):
        route = fake_route(["Start in Manila", "Arrive in Makati"], ["Leave Makati", "Arrive in Pasig"])
        with patch.object(app, "get_route", return_value=(0, {"route": route}, "")):
            response = self.post(["Makati"])

        steps = response.get_json()["steps"]
        self.assertEqual([s["n"] for s in steps], [1, 2, 3, 4])
        self.assertEqual(steps[2]["narrative"], "Leave Makati")

    def test_history_saves_only_the_start_and_the_destination(self):
        with patch.object(app, "get_route",
                          return_value=(0, {"route": fake_route(["a"], ["b"])}, "")):
            self.post(["Makati"])

        trips = self.client.get("/api/history").get_json()["trips"]
        self.assertEqual(len(trips), 1)
        self.assertEqual((trips[0]["from"], trips[0]["to"]), ("Manila", "Pasig"))
        self.assertNotIn("Makati", trips[0].values())


if __name__ == "__main__":
    unittest.main()
