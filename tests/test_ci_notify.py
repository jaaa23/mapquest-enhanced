"""Tests for ci_notify.py (TKT-503): Jenkins build notices in Webex.

Every Webex call is mocked, and the token and room ID are patched, so these
tests never post to the real room even when a developer's .env has a token.
"""

import unittest
from unittest.mock import MagicMock, patch

import requests

import ci_notify
import webex_api

JENKINS_ENV = {
    "JOB_NAME": "mapquest-enhanced",
    "BUILD_NUMBER": "12",
    "GIT_COMMIT": "abc1234def5678",
    "BUILD_URL": "http://localhost:8080/job/mapquest-enhanced/12/",
}


class FormatBuildMessageTests(unittest.TestCase):
    """The Markdown text for each kind of result."""

    def test_success_shows_check_mark_and_passed(self):
        message = ci_notify.format_build_message("SUCCESS", "mapquest-enhanced", "12", "", "")
        self.assertEqual(message, "✅ **Jenkins build #12 passed** · mapquest-enhanced")

    def test_failure_shows_cross_and_failed(self):
        message = ci_notify.format_build_message("FAILURE", "mapquest-enhanced", "13", "", "")
        self.assertTrue(message.startswith("❌ **Jenkins build #13 failed**"))

    def test_other_results_show_a_warning(self):
        message = ci_notify.format_build_message("ABORTED", "mapquest-enhanced", "14", "", "")
        self.assertTrue(message.startswith("⚠️ **Jenkins build #14 aborted**"))

    def test_commit_is_shortened_and_link_is_added(self):
        message = ci_notify.format_build_message(
            "SUCCESS", "mapquest-enhanced", "12", "abc1234def5678",
            "http://localhost:8080/job/mapquest-enhanced/12/",
        )
        self.assertIn("Commit `abc1234` · [Open build](http://localhost:8080/job/mapquest-enhanced/12/)", message)
        self.assertNotIn("abc1234d", message)

    def test_no_link_when_url_is_empty(self):
        message = ci_notify.format_build_message("SUCCESS", "mapquest-enhanced", "12", "abc1234", "")
        self.assertIn("Commit `abc1234`", message)
        self.assertNotIn("Open build", message)


class ReadBuildInfoTests(unittest.TestCase):
    """The Jenkins environment variables, with defaults for a manual run."""

    def test_reads_the_four_jenkins_variables(self):
        self.assertEqual(
            ci_notify.read_build_info(JENKINS_ENV),
            ("mapquest-enhanced", "12", "abc1234def5678", "http://localhost:8080/job/mapquest-enhanced/12/"),
        )

    def test_defaults_when_not_run_by_jenkins(self):
        self.assertEqual(ci_notify.read_build_info({}), ("mapquest-enhanced", "local", "", ""))


class NotifyTests(unittest.TestCase):
    """Posting to Webex, with requests.post always mocked."""

    def set_webex(self, token, room):
        """Patch the token and room ID that webex_api read from the environment."""
        for name, value in (("WEBEX_TOKEN", token), ("WEBEX_ROOM_ID", room)):
            patcher = patch.object(webex_api, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_empty_token_sends_nothing(self):
        self.set_webex("", "room-1")
        with patch.object(webex_api.requests, "post") as post:
            self.assertFalse(ci_notify.notify("SUCCESS", JENKINS_ENV))
        post.assert_not_called()

    def test_empty_room_sends_nothing(self):
        self.set_webex("token-1", "")
        with patch.object(webex_api.requests, "post") as post:
            self.assertFalse(ci_notify.notify("SUCCESS", JENKINS_ENV))
        post.assert_not_called()

    def test_posts_the_formatted_message(self):
        self.set_webex("token-1", "room-1")
        with patch.object(ci_notify.webex_api, "post_message", return_value=True) as post_message:
            self.assertTrue(ci_notify.notify("FAILURE", JENKINS_ENV))
        post_message.assert_called_once_with(
            "❌ **Jenkins build #12 failed** · mapquest-enhanced\n"
            "Commit `abc1234` · [Open build](http://localhost:8080/job/mapquest-enhanced/12/)"
        )

    def test_sends_bearer_token_and_room_id(self):
        self.set_webex("token-1", "room-1")
        with patch.object(webex_api.requests, "post", return_value=MagicMock(status_code=200)) as post:
            self.assertTrue(ci_notify.notify("SUCCESS", JENKINS_ENV))
        _, kwargs = post.call_args
        self.assertEqual(kwargs["headers"], {"Authorization": "Bearer token-1"})
        self.assertEqual(kwargs["json"]["roomId"], "room-1")

    def test_network_error_returns_false_without_raising(self):
        self.set_webex("token-1", "room-1")
        error = requests.exceptions.ConnectionError("no network")
        with patch.object(webex_api.requests, "post", side_effect=error):
            self.assertFalse(ci_notify.notify("SUCCESS", JENKINS_ENV))


class MainTests(unittest.TestCase):
    """The command line never fails a Jenkins build."""

    def test_returns_zero_when_the_notice_is_skipped(self):
        with patch.object(ci_notify, "notify", return_value=False), patch("builtins.print") as printed:
            self.assertEqual(ci_notify.main(["FAILURE"]), 0)
        printed.assert_called_once_with("Webex build notice skipped")

    def test_passes_the_result_and_defaults_to_success(self):
        with patch.object(ci_notify, "notify", return_value=True) as notify, patch("builtins.print"):
            self.assertEqual(ci_notify.main([]), 0)
        self.assertEqual(notify.call_args[0][0], "SUCCESS")


if __name__ == "__main__":
    unittest.main()
