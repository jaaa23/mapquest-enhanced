"""config.py - Settings for the MapQuest Directions app."""

import os

from dotenv import load_dotenv

load_dotenv()

MAIN_API = "https://www.mapquestapi.com/directions/v2/route?"

STATIC_MAP_API = "https://www.mapquestapi.com/staticmap/v5/map?"

MAP_SIZE = "800,480"

MAP_MARGIN = 50

API_KEY = os.getenv("MAPQUEST_KEY", "")

WEBEX_TOKEN = os.getenv("WEBEX_TOKEN", "")
WEBEX_ROOM_ID = os.getenv("WEBEX_ROOM_ID", "")
