import csv
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import insights


class InsightsTests(unittest.TestCase):
    def test_road_warnings_only_include_flags_that_are_true(self):
        route = {
            "hasTollRoad": True,
            "hasBridge": True,
            "hasHighway": False,
            "hasFerry": 1,
        }

        self.assertEqual(
            insights.road_warnings(route),
            ["Toll roads", "Bridges"],
        )

    def test_arrival_time_uses_real_time_and_falls_back_to_time(self):
        expected = datetime(2026, 11, 3, 10, 0)

        class FixedDateTime(datetime):
            @classmethod
            def now(cls):
                return expected

        with patch.object(insights, "datetime", FixedDateTime):
            self.assertEqual(
                insights.arrival_time({"realTime": 3600, "time": 7200}),
                "11:00 AM",
            )
            self.assertEqual(insights.arrival_time({"time": 1800}), "10:30 AM")

    def test_arrival_time_returns_none_for_invalid_durations(self):
        self.assertIsNone(insights.arrival_time({}))
        self.assertIsNone(insights.arrival_time({"realTime": float("nan")}))
        self.assertIsNone(insights.arrival_time({"realTime": -1}))

    def test_fuel_estimates_round_and_reject_invalid_inputs(self):
        self.assertEqual(insights.fuel_liters(100, 12), 8.33)
        self.assertEqual(insights.fuel_cost(100, 12, 65), 541.45)
        self.assertEqual(insights.fuel_liters(0, 12), 0)
        self.assertIsNone(insights.fuel_liters(100, None))
        self.assertIsNone(insights.fuel_liters(-1, 12))
        self.assertIsNone(insights.fuel_liters(100, 0))
        self.assertIsNone(insights.fuel_cost(100, 12, None))

    def test_history_returns_newest_first_and_obeys_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            history_path = os.path.join(directory, "history.csv")
            with patch.object(insights, "HISTORY_FILE", history_path):
                self.assertEqual(insights.load_history(), [])
                for origin in ("Manila", "Quezon City", "Makati"):
                    insights.save_trip(origin, "Pasig", {
                        "distance": 12.345,
                        "formattedTime": "00:20:00",
                    })

                trips = insights.load_history(limit=2)
                self.assertEqual([trip["from"] for trip in trips], ["Makati", "Quezon City"])
                self.assertEqual(trips[0]["distance"], 12.35)
                self.assertEqual(trips[0]["duration"], "00:20:00")
                self.assertEqual(insights.load_history(limit=0), [])

                with open(history_path, newline="", encoding="utf-8") as history_file:
                    rows = list(csv.reader(history_file))
                self.assertEqual(rows[0], list(insights.HISTORY_FIELDS))
                self.assertEqual(len(rows), 4)

    def test_clear_history_removes_trips_and_allows_new_ones(self):
        with tempfile.TemporaryDirectory() as directory:
            history_path = os.path.join(directory, "history.csv")
            route = {"distance": 12.345, "formattedTime": "00:20:00"}
            with patch.object(insights, "HISTORY_FILE", history_path):
                insights.clear_history()  # no file yet: nothing to do

                insights.save_trip("Manila", "Pasig", route)
                insights.clear_history()
                self.assertFalse(os.path.exists(history_path))
                self.assertEqual(insights.load_history(), [])

                insights.save_trip("Makati", "Pasig", route)
                self.assertEqual([trip["from"] for trip in insights.load_history()], ["Makati"])


if __name__ == "__main__":
    unittest.main()
