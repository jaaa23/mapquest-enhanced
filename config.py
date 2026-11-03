"""
config.py - Settings for the MapQuest Directions app.

The API key is NOT written in the code. It is read from a file named .env
(which is listed in .gitignore, so it never goes to GitHub) or from an
environment variable called MAPQUEST_KEY.

Setup: copy .env.example to .env and paste your own key after the = sign.
"""

import os

from dotenv import load_dotenv

# Read the .env file (if it exists) into environment variables.
load_dotenv()

# Base URL of the MapQuest Directions "route" endpoint.
MAIN_API = "https://www.mapquestapi.com/directions/v2/route?"

# Your personal MapQuest Consumer Key.
API_KEY = os.getenv("MAPQUEST_KEY", "")

# Conversion factor used by the lab (US gallons to liters).
GALLON_TO_LITER = 3.785
