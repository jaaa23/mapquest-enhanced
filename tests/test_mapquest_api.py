import unittest
import urllib.parse

from mapquest_api import build_url


class BuildUrlTests(unittest.TestCase):
    def test_build_url_includes_unit_route_type_and_avoids(self):
        url = build_url(
            "Manila",
            "Pasig",
            unit="m",
            route_type="shortest",
            avoids=["Toll Road", "Limited Access"],
        )

        query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        self.assertEqual(query["unit"], ["m"])
        self.assertEqual(query["routeType"], ["shortest"])
        self.assertEqual(query["avoids"], ["Toll Road", "Limited Access"])


if __name__ == "__main__":
    unittest.main()
