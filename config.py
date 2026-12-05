"""
config.py - Settings for the MapQuest Directions app.

The API key is NOT written in the code. It is read from a file named .env
(which is listed in .gitignore, so it never goes to GitHub) or from an
environment variable called MAPQUEST_KEY.

Setup: copy .env.example to .env and paste your own key after the = sign.

The Webex settings (F9) are optional. When either one is empty, no trip
summary is posted and the rest of the app works as before.
"""

import os

from dotenv import load_dotenv

# Read the .env file (if it exists) into environment variables.
load_dotenv()

# Base URL of the MapQuest Directions "route" endpoint.
MAIN_API = "https://www.mapquestapi.com/directions/v2/route?"

# Base URL of the MapQuest Static Map API (draws a route as an image).
STATIC_MAP_API = "https://www.mapquestapi.com/staticmap/v5/map?"

# Size of the route map image, in pixels (width,height).
MAP_SIZE = "800,480"

# Empty space, in pixels, kept around the route so the whole path fits in the map.
MAP_MARGIN = 50

# Your personal MapQuest Consumer Key.
API_KEY = os.getenv("MAPQUEST_KEY", "")

# Webex bot token and the ID of the room (space) that gets the trip summaries (F9).
WEBEX_TOKEN = os.getenv("WEBEX_TOKEN", "")
WEBEX_ROOM_ID = os.getenv("WEBEX_ROOM_ID", "")
