"""Tests for the route map (F7, owner: Justine).

MapQuest is mocked in every test, so they need no API key and no internet.
"""

import unittest
import urllib.parse
from unittest.mock import Mock, patch

import requests

import app
import mapquest_api

FAKE_JPEG = b"\xff\xd8\xff\xe0fake-map-image"


def fake_mapquest_reply(status_code=200, content_type="image/jpeg", content=FAKE_JPEG):
    reply = Mock()
    reply.status_code = status_code
    reply.headers = {"Content-Type": content_type}
    reply.content = content
    return reply


class MapEndpointTests(unittest.TestCase):
    def setUp(self):
        app.app.config.update(TESTING=True)
        self.client = app.app.test_client()

    def test_valid_request_returns_the_map_image(self):
        with patch.object(mapquest_api.requests, "get", return_value=fake_mapquest_reply()):
            response = self.client.get("/api/map?orig=Manila&dest=Pasig")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/jpeg")
        self.assertEqual(response.data, FAKE_JPEG)

    def test_missing_location_returns_400_without_calling_mapquest(self):
        for query in ("", "?orig=Manila", "?dest=Pasig", "?orig=%20&dest=Pasig"):
            with self.subTest(query=query):
                with patch.object(mapquest_api.requests, "get") as mapquest:
                    response = self.client.get("/api/map" + query)

                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json()["ok"])
                mapquest.assert_not_called()

    def test_mapquest_error_returns_502(self):
        with patch.object(mapquest_api.requests, "get",
                          return_value=fake_mapquest_reply(status_code=400)):
            response = self.client.get("/api/map?orig=Nowhere&dest=Pasig")

        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()["ok"])

    def test_reply_that_is_not_an_image_returns_502(self):
        with patch.object(mapquest_api.requests, "get",
                          return_value=fake_mapquest_reply(content_type="text/html", content=b"<html>")):
            response = self.client.get("/api/map?orig=Manila&dest=Pasig")

        self.assertEqual(response.status_code, 502)

    def test_network_error_returns_502(self):
        with patch.object(mapquest_api.requests, "get",
                          side_effect=requests.exceptions.ConnectionError):
            response = self.client.get("/api/map?orig=Manila&dest=Pasig")

        self.assertEqual(response.status_code, 502)
        self.assertIn("Could not reach MapQuest", response.get_json()["message"])

    def test_api_key_is_never_sent_to_the_browser(self):
        with patch.object(mapquest_api, "API_KEY", "SECRET-TEST-KEY"), \
             patch.object(mapquest_api.requests, "get", return_value=fake_mapquest_reply()):
            image = self.client.get("/api/map?orig=Manila&dest=Pasig")
        with patch.object(mapquest_api, "API_KEY", "SECRET-TEST-KEY"), \
             patch.object(mapquest_api.requests, "get",
                          return_value=fake_mapquest_reply(status_code=500)):
            error = self.client.get("/api/map?orig=Manila&dest=Pasig")
        page = self.client.get("/")

        for response in (image, error, page):
            self.assertNotIn(b"SECRET-TEST-KEY", response.data)
            self.assertNotIn("SECRET-TEST-KEY", str(response.headers))


class BuildMapUrlTests(unittest.TestCase):
    def test_url_has_start_end_size_and_key(self):
        with patch.object(mapquest_api, "API_KEY", "abc123"):
            url = mapquest_api.build_map_url("Manila, PH", "Pasig, PH")

        self.assertTrue(url.startswith(mapquest_api.STATIC_MAP_API))
        params = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(params["start"], ["Manila, PH"])
        self.assertEqual(params["end"], ["Pasig, PH"])
        self.assertEqual(params["key"], ["abc123"])
        self.assertEqual(params["size"], [mapquest_api.MAP_SIZE])


if __name__ == "__main__":
    unittest.main()
