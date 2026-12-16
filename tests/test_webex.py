import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import requests

import app
import insights
import webex_api

ROUTE = {
    "distance": 12.3,
    "formattedTime": "00:35:10",
    "realTime": 2110,
    "legs": [{"maneuvers": [{"narrative": "Continue ahead", "distance": 2}]}],
}

SUMMARY = {
    "from": "Manila",
    "to": "Pasig",
    "duration": "00:35:10",
    "distance": 12.3,
    "unit": "km",
    "fuelLiters": 1.03,
    "fuelCost": 66.95,
    "arrival": "03:45 PM",
}


class WebexDirectionsTests(unittest.TestCase):
    """POST /api/directions with send_trip_summary mocked: it never reaches Webex."""

    def setUp(self):
        # Never post to the real Webex room, even if .env holds a real token.
        self.send_summary = MagicMock(return_value=False)
        self.webex_patch = patch.object(app.webex_api, "send_trip_summary", self.send_summary)
        self.webex_patch.start()
        self.addCleanup(self.webex_patch.stop)

        app.app.config.update(TESTING=True)
        self.client = app.app.test_client()
        self.history_directory = tempfile.TemporaryDirectory()
        history_path = os.path.join(self.history_directory.name, "trip_history.csv")
        self.history_patch = patch.object(insights, "HISTORY_FILE", history_path)
        self.history_patch.start()
        self.addCleanup(self.history_patch.stop)
        self.addCleanup(self.history_directory.cleanup)

    def post_directions(self, orig="Manila", dest="Pasig", status=0, stops=None):
        """Post the form with get_route mocked to return the given MapQuest status."""
        json_data = {"route": ROUTE} if status == 0 else {}
        form = {"orig": orig, "dest": dest, "unit": "k", "kmPerLiter": "12", "fuelPrice": "65"}
        if stops is not None:
            form["stops"] = stops
        with patch.object(app, "get_route", return_value=(status, json_data, "")):
            return self.client.post("/api/directions", json=form)

    def test_trip_with_stops_sends_the_stops_in_the_summary(self):
        response = self.post_directions(stops=["  Makati ", "", "Taguig"])

        self.assertEqual(response.status_code, 200)
        self.send_summary.assert_called_once()
        summary = self.send_summary.call_args.args[0]
        # The cleaned stops from read_stops, the same ones the page gets.
        self.assertEqual(summary["stops"], ["Makati", "Taguig"])
        self.assertEqual(summary, response.get_json()["summary"])
        self.assertEqual(webex_api.format_trip_message(summary).splitlines()[0],
                         "**Trip summary** · Manila → Makati → Taguig → Pasig")

    def test_too_many_stops_does_not_send_a_summary(self):
        response = self.post_directions(stops=["A", "B", "C", "D"])

        self.assertEqual(response.status_code, 400)
        self.send_summary.assert_not_called()

    def test_successful_route_sends_the_summary_once(self):
        response = self.post_directions()

        self.assertEqual(response.status_code, 200)
        self.send_summary.assert_called_once()
        summary = self.send_summary.call_args.args[0]
        self.assertEqual(summary["from"], "Manila")
        self.assertEqual(summary["to"], "Pasig")
        self.assertEqual(summary["distance"], 12.3)
        self.assertEqual(summary["unit"], "km")

    def test_webex_sent_is_true_when_the_summary_was_posted(self):
        self.send_summary.return_value = True

        response = self.post_directions()

        self.assertEqual(response.status_code, 200)
        self.assertIs(response.get_json()["webexSent"], True)

    def test_webex_sent_is_false_when_webex_is_not_configured(self):
        # Use the real send_trip_summary with empty settings: no network call is made.
        self.webex_patch.stop()
        with patch.object(webex_api, "WEBEX_TOKEN", ""), \
                patch.object(webex_api.requests, "post") as mock_post:
            response = self.post_directions()
        self.webex_patch.start()

        self.assertEqual(response.status_code, 200)
        self.assertIs(response.get_json()["webexSent"], False)
        mock_post.assert_not_called()

    def test_webex_sent_is_false_when_sending_raises(self):
        self.send_summary.side_effect = Exception("Webex bug")

        with self.assertLogs("app", level="WARNING"):
            response = self.post_directions()

        self.assertIs(response.get_json()["webexSent"], False)

    def test_failed_route_does_not_send_a_summary(self):
        response = self.post_directions(orig="Nowhere", status=402)

        self.assertEqual(response.status_code, 400)
        self.send_summary.assert_not_called()

    def test_missing_location_does_not_send_a_summary(self):
        response = self.post_directions(dest="")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["status"], 611)
        self.send_summary.assert_not_called()

    def test_webex_error_does_not_change_the_directions_reply(self):
        # A fixed arrival time, so both replies are the same even if the minute changes.
        with patch.object(insights, "arrival_time", return_value="03:45 PM"):
            normal = self.post_directions()
            self.send_summary.side_effect = Exception("Webex bug")
            with self.assertLogs("app", level="WARNING") as logs:
                broken = self.post_directions()

        self.assertEqual(broken.status_code, 200)
        self.assertEqual(broken.get_json(), normal.get_json())
        self.assertEqual(logs.output, ["WARNING:app:Webex summary failed: Exception"])


class WebexApiTests(unittest.TestCase):
    """webex_api.py with requests.post mocked and fake settings."""

    def setUp(self):
        for name, value in (("WEBEX_TOKEN", "fake-token"), ("WEBEX_ROOM_ID", "fake-room")):
            setting = patch.object(webex_api, name, value)
            setting.start()
            self.addCleanup(setting.stop)

        self.post_patch = patch.object(webex_api.requests, "post")
        self.mock_post = self.post_patch.start()
        self.addCleanup(self.post_patch.stop)
        self.mock_post.return_value.status_code = 200

    def test_connection_error_returns_false_without_raising(self):
        self.mock_post.side_effect = requests.exceptions.ConnectionError("fake-token in here")

        with self.assertLogs("webex_api", level="WARNING") as logs:
            result = webex_api.send_trip_summary(SUMMARY)

        self.assertFalse(result)
        self.assertNotIn("fake-token", "\n".join(logs.output))

    def test_empty_token_makes_no_network_call(self):
        with patch.object(webex_api, "WEBEX_TOKEN", ""):
            self.assertFalse(webex_api.send_trip_summary(SUMMARY))
        self.mock_post.assert_not_called()

    def test_empty_room_id_makes_no_network_call(self):
        with patch.object(webex_api, "WEBEX_ROOM_ID", ""):
            self.assertFalse(webex_api.send_trip_summary(SUMMARY))
        self.mock_post.assert_not_called()

    def test_post_message_sends_url_bearer_header_and_json(self):
        self.assertTrue(webex_api.post_message("hello"))

        self.mock_post.assert_called_once_with(
            "https://webexapis.com/v1/messages",
            headers={"Authorization": "Bearer fake-token"},
            json={"roomId": "fake-room", "markdown": "hello"},
            timeout=5,
        )

    def test_post_message_returns_false_when_webex_does_not_answer_200(self):
        self.mock_post.return_value.status_code = 401

        with self.assertLogs("webex_api", level="WARNING"):
            self.assertFalse(webex_api.post_message("hello"))

    def test_send_trip_summary_posts_the_formatted_message(self):
        self.assertTrue(webex_api.send_trip_summary(SUMMARY))

        sent = self.mock_post.call_args.kwargs["json"]["markdown"]
        self.assertEqual(sent, webex_api.format_trip_message(SUMMARY))


class FormatTripMessageTests(unittest.TestCase):
    def test_message_has_route_distance_time_arrival_and_fuel(self):
        message = webex_api.format_trip_message(SUMMARY)

        self.assertEqual(message, (
            "**Trip summary** · Manila → Pasig\n"
            "Distance: 12.3 km · Time: 00:35:10 · Arrive: 03:45 PM\n"
            "Fuel: 1.03 L (₱66.95)"
        ))

    def test_missing_fuel_and_arrival_are_left_out(self):
        summary = dict(SUMMARY, unit="mi", fuelLiters=None, fuelCost=None, arrival=None)

        message = webex_api.format_trip_message(summary)

        self.assertIn("12.3 mi", message)
        self.assertNotIn("Fuel", message)
        self.assertNotIn("Arrive", message)

    def test_fuel_without_a_price_has_no_cost(self):
        message = webex_api.format_trip_message(dict(SUMMARY, fuelCost=None))

        self.assertIn("Fuel: 1.03 L", message)
        self.assertNotIn("₱", message)

    def test_stops_appear_in_order_between_start_and_destination(self):
        message = webex_api.format_trip_message(dict(SUMMARY, stops=["Makati", "Taguig"]))

        self.assertEqual(message.splitlines()[0],
                         "**Trip summary** · Manila → Makati → Taguig → Pasig")

    def test_empty_or_missing_stops_give_a_direct_route(self):
        for summary in (dict(SUMMARY, stops=[]), SUMMARY):
            first_line = webex_api.format_trip_message(summary).splitlines()[0]
            self.assertEqual(first_line, "**Trip summary** · Manila → Pasig")


if __name__ == "__main__":
    unittest.main()
