"""
display.py - Everything the user sees on screen.

Owner: Member 3 (Feature F3 - colored output and tables)

Right now these functions print plain text exactly like the lab.
F3 replaces the print() calls with the `rich` library (colors, tables, panels).
Keep the function names the same so main.py does not need to change.
"""

LINE = "============================================="
STARS = "**********************************************"


def show_url(url):
    """Print the request URL (the key should already be hidden by safe_url)."""
    print("URL: " + url)


def show_summary(orig, dest, route):
    """Print the trip summary: duration, distance and fuel.

    Args:
        orig (str), dest (str): what the user typed
        route (dict): json_data["route"] from the API
    """
    # TODO (F3, Member 3): show this as a rich Table or Panel with colors.
    # NOTE: after F2 adds unit=k, route["distance"] is already in km,
    #       so remove the * 1.61 conversion and show the right unit label.
    print("API Status: 0 = A successful route call.\n")
    print(LINE)
    print("Directions from " + orig + " to " + dest)
    print("Trip Duration:   " + route["formattedTime"])
    print("Kilometers:      " + "{:.2f}".format(route["distance"] * 1.61))
    fuel = route.get("fuelUsed")
    if fuel is not None:
        print("Fuel Used (Ltr): " + "{:.2f}".format(fuel * 3.78))
    else:
        print("Fuel Used (Ltr): not provided by MapQuest")
    print(LINE)


def show_maneuvers(route):
    """Print each turn-by-turn instruction with its distance."""
    # TODO (F3, Member 3): show this as a numbered rich Table.
    for each in route["legs"][0]["maneuvers"]:
        km = each["distance"] * 1.61
        print(each["narrative"] + " (" + "{:.2f}".format(km) + " km)")
    print(LINE + "\n")


def show_error(status):
    """Print a friendly message for a non-zero API status code."""
    # TODO (F3, Member 3): print errors in red.
    print(STARS)
    if status == 402:
        print("Status Code: " + str(status) + "; Invalid user inputs for one or both locations.")
    elif status == 611:
        print("Status Code: " + str(status) + "; Missing an entry for one or both locations.")
    else:
        print("For Status Code: " + str(status) + "; Refer to:")
        print("https://developer.mapquest.com/documentation/directions-api/status-codes")
    print(STARS + "\n")
