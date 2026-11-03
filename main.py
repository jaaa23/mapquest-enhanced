"""
main.py - Start here. Runs the MapQuest Directions app.

Owner: Member 1 (Feature F1 - menu, settings and input validation)

Run:  python3 main.py
Quit: type q or quit at any prompt.

How the files fit together:
    main.py         asks the user for input and controls the loop
    mapquest_api.py builds the URL and calls the MapQuest API
    display.py      prints results on screen
    insights.py     computes extra trip info (warnings, ETA, cost, history)
    config.py       loads the API key from .env
"""

import display
import insights
from config import API_KEY
from mapquest_api import get_route, safe_url

QUIT_WORDS = ("q", "quit")


def main():
    """Main loop: ask for two locations, show directions, repeat until quit."""
    if not API_KEY:
        print("No API key found. Copy .env.example to .env and paste your MapQuest key.")
        return

    # TODO (F1, Member 1):
    #   - show a welcome banner and a small menu (directions / settings / history / help / quit)
    #   - settings: let the user pick km or miles, route type, avoid tolls or highways,
    #     and pass those choices to get_route() once F2 supports them
    #   - make quit case-insensitive and strip spaces ("  Quit " should work)
    #   - reject empty input BEFORE calling the API (saves your free quota)
    #   - catch network errors (requests.exceptions.RequestException) with a friendly message
    while True:
        orig = input("Starting Location: ")
        if orig in QUIT_WORDS:
            break
        dest = input("Destination: ")
        if dest in QUIT_WORDS:
            break

        status, json_data, url = get_route(orig, dest)
        display.show_url(safe_url(url))

        if status == 0:
            route = json_data["route"]
            display.show_summary(orig, dest, route)
            display.show_maneuvers(route)
            insights.save_trip(orig, dest, route)
        else:
            display.show_error(status)


if __name__ == "__main__":
    main()
