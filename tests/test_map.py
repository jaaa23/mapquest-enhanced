"""Tests for the route map (F7, owner: Justine).

MapQuest is mocked in every test, so they need no API key and no internet.
GET /api/map first asks for the route (app.get_route), then for the image
(mapquest_api.requests.get), so both are mocked.
"""

import unittest
import urllib.parse
from unittest.mock import Mock, patch

import requests

import app
import mapquest_api

FAKE_JPEG = b"\xff\xd8\xff\xe0fake-map-image"
BOUNDING_BOX = {"ul": {"lat": 14.6183, "lng": 120.9849}, "lr": {"lat": 14.6049, "lng": 120.9911}}
FAKE_ROUTE = (0, {"route": {"sessionId": "SESSION-1", "boundingBox": BOUNDING_BOX}}, "")


def fake_image_reply(status_code=200, content_type="image/jpeg", content=FAKE_JPEG):
    reply = Mock()
    reply.status_code = status_code
    reply.headers = {"Content-Type": content_type}
    reply.content = content
    return reply


class MapEndpointTests(unittest.TestCase):
    def setUp(self):
        app.app.config.update(TESTING=True)
        self.client = app.app.test_client()

    def get_map(self, query, route=FAKE_ROUTE, image=None):
        """Call /api/map with MapQuest mocked; return (response, route mock, image mock)."""
        with patch.object(app, "get_route", return_value=route) as route_mock, \
             patch.object(mapquest_api.requests, "get",
                          return_value=image or fake_image_reply()) as image_mock:
            response = self.client.get("/api/map" + query)
        return response, route_mock, image_mock

    def test_valid_request_returns_the_map_image(self):
        response, _route, _image = self.get_map("?orig=Manila&dest=Pasig")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/jpeg")
        self.assertEqual(response.data, FAKE_JPEG)

    def test_map_draws_the_same_route_and_fits_it_in_the_picture(self):
        _response, _route, image = self.get_map("?orig=Manila&dest=Pasig")

        url = image.call_args.args[0]
        params = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(params["session"], ["SESSION-1"])
        self.assertEqual(params["boundingBox"], ["14.6183,120.9849,14.6049,120.9911"])

    def test_route_options_are_passed_on_and_bad_ones_dropped(self):
        query = "?orig=Manila&dest=Pasig&routeType=shortest&avoids=Toll+Road&avoids=Ferry"
        _response, route, _image = self.get_map(query)

        route.assert_called_once_with("Manila", "Pasig", "k", "shortest", ["Toll Road"], [])

    def test_stops_are_passed_on_in_order_and_blank_ones_dropped(self):
        query = "?orig=Manila&dest=Pasig&stops=Makati&stops=+&stops=Taguig"
        response, route, _image = self.get_map(query)

        self.assertEqual(response.status_code, 200)
        route.assert_called_once_with("Manila", "Pasig", "k", "fastest", [], ["Makati", "Taguig"])

    def test_too_many_stops_returns_400_without_calling_mapquest(self):
        response, route, image = self.get_map("?orig=Manila&dest=Pasig" + "&stops=A" * 4)

        self.assertEqual(response.status_code, 400)
        route.assert_not_called()
        image.assert_not_called()

    def test_missing_location_returns_400_without_calling_mapquest(self):
        for query in ("", "?orig=Manila", "?dest=Pasig", "?orig=%20&dest=Pasig"):
            with self.subTest(query=query):
                response, route, image = self.get_map(query)

                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json()["ok"])
                route.assert_not_called()
                image.assert_not_called()

    def test_route_not_found_returns_502_without_asking_for_an_image(self):
        response, _route, image = self.get_map("?orig=Nowhere&dest=Pasig", route=(402, {}, ""))

        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()["ok"])
        image.assert_not_called()

    def test_mapquest_image_error_returns_502(self):
        response, _route, _image = self.get_map("?orig=Manila&dest=Pasig",
                                                image=fake_image_reply(status_code=400))

        self.assertEqual(response.status_code, 502)
        self.assertFalse(response.get_json()["ok"])

    def test_reply_that_is_not_an_image_returns_502(self):
        not_image = fake_image_reply(content_type="text/html", content=b"<html>")
        response, _route, _image = self.get_map("?orig=Manila&dest=Pasig", image=not_image)

        self.assertEqual(response.status_code, 502)

    def test_network_error_returns_502(self):
        with patch.object(app, "get_route", side_effect=requests.exceptions.ConnectionError):
            response = self.client.get("/api/map?orig=Manila&dest=Pasig")

        self.assertEqual(response.status_code, 502)
        self.assertIn("Could not reach MapQuest", response.get_json()["message"])

    def test_api_key_is_never_sent_to_the_browser(self):
        with patch.object(mapquest_api, "API_KEY", "SECRET-TEST-KEY"):
            image, _route, _image = self.get_map("?orig=Manila&dest=Pasig")
            error, _route, _image = self.get_map("?orig=Manila&dest=Pasig",
                                                 image=fake_image_reply(status_code=500))
            page = self.client.get("/")

        for response in (image, error, page):
            self.assertNotIn(b"SECRET-TEST-KEY", response.data)
            self.assertNotIn("SECRET-TEST-KEY", str(response.headers))


class BuildMapUrlTests(unittest.TestCase):
    def test_url_has_session_bounding_box_margin_size_and_key(self):
        with patch.object(mapquest_api, "API_KEY", "abc123"):
            url = mapquest_api.build_map_url("SESSION-1", BOUNDING_BOX)

        self.assertTrue(url.startswith(mapquest_api.STATIC_MAP_API))
        params = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(params["key"], ["abc123"])
        self.assertEqual(params["session"], ["SESSION-1"])
        self.assertEqual(params["boundingBox"], ["14.6183,120.9849,14.6049,120.9911"])
        self.assertEqual(params["margin"], [str(mapquest_api.MAP_MARGIN)])
        self.assertEqual(params["size"], [mapquest_api.MAP_SIZE])


if __name__ == "__main__":
    unittest.main()
