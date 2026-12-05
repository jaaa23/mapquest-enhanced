import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import app
import insights


class DirectionsEndpointTests(unittest.TestCase):
    def setUp(self):
        # Never post to the real Webex room, even if .env holds a real token.
        self.webex_patch = patch.object(app.webex_api, "send_trip_summary", MagicMock(return_value=False))
        self.webex_patch.start()
        self.addCleanup(self.webex_patch.stop)

        app.app.config.update(TESTING=True)
        self.client = app.app.test_client()
        self.history_directory = tempfile.TemporaryDirectory()
        self.history_path = os.path.join(self.history_directory.name, "trip_history.csv")
        self.history_patch = patch.object(insights, "HISTORY_FILE", self.history_path)
        self.history_patch.start()
        self.addCleanup(self.history_patch.stop)
        self.addCleanup(self.history_directory.cleanup)

    def test_directions_reply_includes_converted_fuel_insights_and_saves_trip(self):
        route = {
            "distance": 10,
            "formattedTime": "00:30:00",
            "realTime": 1800,
            "hasTollRoad": True,
            "legs": [{"maneuvers": [{"narrative": "Continue ahead", "distance": 2}]}],
        }
        with patch.object(app, "get_route", return_value=(0, {"route": route}, "")):
            response = self.client.post("/api/directions", json={
                "orig": "Manila",
                "dest": "Pasig",
                "unit": "m",
                "kmPerLiter": "10",
                "fuelPrice": "65",
            })

        self.assertEqual(response.status_code, 200)
        reply = response.get_json()
        self.assertEqual(reply["summary"]["distance"], 10)
        self.assertEqual(reply["summary"]["unit"], "mi")
        self.assertEqual(reply["summary"]["fuelLiters"], 1.61)
        self.assertEqual(reply["summary"]["fuelCost"], 104.65)
        self.assertIsNotNone(reply["summary"]["arrival"])
        self.assertEqual(reply["warnings"], ["Toll roads"])
        self.assertEqual(reply["steps"][0]["narrative"], "Continue ahead")

        history = self.client.get("/api/history").get_json()["trips"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["from"], "Manila")

    def test_invalid_location_returns_error_without_saving_history(self):
        with patch.object(app, "get_route", return_value=(402, {}, "")):
            response = self.client.post("/api/directions", json={
                "orig": "Unknown",
                "dest": "Pasig",
            })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])
        self.assertEqual(self.client.get("/api/history").get_json()["trips"], [])

    def test_missing_location_returns_clear_611_error_without_calling_mapquest(self):
        requests = (
            {"orig": "", "dest": "Pasig"},
            {"orig": "Manila"},
        )

        for request_data in requests:
            with self.subTest(request_data=request_data):
                with patch.object(app, "get_route") as get_route:
                    response = self.client.post("/api/directions", json=request_data)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()["status"], 611)
                self.assertIn(
                    "starting location and a destination",
                    response.get_json()["message"],
                )
                get_route.assert_not_called()

    def test_network_error_returns_502(self):
        with patch.object(
            app,
            "get_route",
            side_effect=app.requests.exceptions.ConnectionError("offline"),
        ):
            response = self.client.post("/api/directions", json={
                "orig": "Manila",
                "dest": "Pasig",
            })

        self.assertEqual(response.status_code, 502)
        self.assertIn("Could not reach MapQuest", response.get_json()["message"])

    def test_read_options_uses_defaults_and_drops_unknown_avoids(self):
        options = app.read_options({
            "unit": "invalid",
            "routeType": "invalid",
            "avoids": ["Toll Road", "Unpaved Road", "Limited Access"],
        })

        self.assertEqual(options, ("k", "fastest", ["Toll Road", "Limited Access"]))

    def test_delete_history_clears_saved_trips(self):
        insights.save_trip("Manila", "Pasig", {"distance": 10, "formattedTime": "00:30:00"})

        response = self.client.delete("/api/history")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"ok": True})
        self.assertEqual(self.client.get("/api/history").get_json()["trips"], [])

    def test_delete_history_reports_a_file_that_cannot_be_deleted(self):
        with patch.object(insights, "clear_history", side_effect=PermissionError):
            response = self.client.delete("/api/history")

        self.assertEqual(response.status_code, 500)
        self.assertFalse(response.get_json()["ok"])
        self.assertIn("trip_history.csv", response.get_json()["message"])


if __name__ == "__main__":
    unittest.main()
