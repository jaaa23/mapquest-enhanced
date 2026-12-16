# MapQuest Directions – Web

[![CI](https://github.com/jaaa23/mapquest-enhanced/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jaaa23/mapquest-enhanced/actions/workflows/ci.yml?query=branch%3Amain)

A local web app that gives turn-by-turn directions between two places using the
**MapQuest Directions API**. A Python **Flask** server talks to MapQuest and keeps
the API key private; the page is plain **HTML, CSS and JavaScript**.

It starts from the final code of Cisco DEVASC **Lab 4.9.2 – Integrate a REST API
in a Python Application** (kept unchanged in `original/`) and adds team-built
enhancements.

*Screenshot of the map dashboard: to be added (TKT-523).*

## Features

| # | Feature | Owner | Main files | Status |
|---|---------|-------|------------|--------|
| F1 | Trip form: input checks, loading state, avoid options, trip history panel | Miguel | `static/js/form.js`, `static/js/history.js` | Done (PR #4, PR #6) |
| F2 | API options (km/miles, route type, avoid tolls/highways) and the Flask backend | Jarrel | `mapquest_api.py`, `app.py` | Done (PR #2) |
| F3 | Page layout and styling | Justine | `templates/index.html`, `static/css/style.css` | Done (PR #5) |
| F4 | Trip insights (warnings, arrival time, fuel cost, history file) and results display | Angelo | `insights.py`, `static/js/results.js` | Done (commit 696b40b) |
| F6 | Multiple stops: up to 3 stops between the start and the destination | Miguel | `static/js/form.js`, `app.py`, `mapquest_api.py` | Done (PR #21) |
| F7 | Route map: the route drawn as a MapQuest static map image in the results | Justine | `mapquest_api.py`, `app.py`, `static/js/results.js` | Done (PR #19) |
| F8 | Automated tests for the error paths and route options: missing location (611), network failure (502), option fallbacks, request URL parameters | Angelo | `tests/test_app.py`, `tests/test_mapquest_api.py` | Done (PR #22) |
| F9 | Webex trip summary: posts every successful route to the team's Webex room | Jarrel | `webex_api.py`, `app.py` | Done (PR #20) |
| TKT-502 | Jenkins pipeline: builds and tests every commit to `main` | Jarrel | `Jenkinsfile` | In review |
| TKT-503 | Jenkins build notices: posts every build result to the team's Webex room | Jarrel | `ci_notify.py`, `Jenkinsfile` | In review |

## Progress so far

- **Repository:** the Lab 4.9.2 code was moved into this repository and split into modules.
- **Web app (PR #1):** the terminal app was replaced with the Flask web app.
- **F2, API options and backend (PR #2):**
  - Requests now send MapQuest's `unit`, `routeType` and `avoids` parameters.
  - `app.py` only accepts allowed option values, and bad input no longer crashes the server.
  - The manual miles-to-km conversion is gone: MapQuest returns distances in the
    chosen unit, labelled `km` or `mi`. Fuel estimates still receive the distance in km.
  - An invalid API key now shows a clear error message instead of blaming the internet connection.

- **F1, trip form and history:**
  - The ticked Avoid checkboxes are now sent as `avoids`, so toll roads and highways can be avoided.
  - The form is checked before anything is sent: empty locations, the same start and destination,
    and fuel numbers that are not positive. The bad field gets the `input-error` class and the cursor.
  - While waiting, the button is disabled and reads "Getting directions...", and it gets the
    `loading` class. It always comes back, even after an error.
  - A server that can't be reached, or that crashes without a JSON reply, shows a clear message.
  - Recent trips are shown as a table. Clicking a trip (or pressing Enter on it) puts its start
    and destination back into the form and gets the directions again. History only stores the
    two locations, so the other options stay as they are.
  - A Clear button beside the Recent trips heading deletes all saved trips, after asking first.

- **F4, trip insights and results:**
  - Route flags are shown as road-warning badges, and the results use a responsive summary card
    for distance, duration and estimated arrival.
  - Fuel use is estimated from kilometers and the entered km/L efficiency; cost is estimated
    from fuel use and the entered price per liter. Fuel values are omitted when inputs are blank.
  - Successful trips are saved in the local, Git-ignored `trip_history.csv` file and returned
    newest first by `/api/history`.
  - Automated tests cover route warnings, arrival and fuel calculations, history persistence,
    mile-to-kilometer fuel conversion, and the directions/history endpoints.

- **F6, multiple stops (PR #21):**
  - "+ Add stop" adds up to 3 stop boxes between the start and the destination; each has a
    remove (x) button. Filled-in stops are sent in order as `stops`, blank ones are left out.
  - Each stop goes to MapQuest as an extra `to`, and the steps of every leg are shown as one list.
  - The summary reads "From Manila via Makati to Pasig". History still saves only the start
    and the destination.

- **F7, route map (PR #19):**
  - The results show the route as a map image from `GET /api/map`. The server asks MapQuest
    for the route and then for a static map of that exact route, zoomed to fit the whole path,
    so the API key never reaches the browser.
  - The map follows the route type, avoid options and stops, so it matches the directions.
    If the map fails, it stays hidden and the directions still show.

- **F9, Webex trip summary (PR #20):**
  - After every successful route the server posts a short summary (route with stops, distance,
    time, arrival, fuel) to the team's Webex room. See [Webex trip summary (F9)](#webex-trip-summary-f9).
  - It is optional: without `WEBEX_TOKEN` and `WEBEX_ROOM_ID` nothing is posted, and a Webex
    problem never breaks the directions.

- **Interactive map dashboard (TKT-523):**
  - A full-screen Leaflet map shows the route line and a pin for the start, each stop and the
    destination. The panels float over it: form, summary and insights on the left, and the
    Steps, History and Compare tabs on the right.
  - Both map styles use OpenStreetMap tiles, so no extra key is needed. "Light" is the same map,
    softened with CSS.
  - After a search the form collapses to one line; Edit or New route opens it again.
  - Leaflet comes from a CDN. If it can't load, the page shows the static route map (F7) instead.

**Next (Project Activity 4):** add the backlog features in [`BACKLOG.md`](BACKLOG.md). The
GitHub Actions pipeline (F5) is described in [CI/CD pipeline](#cicd-pipeline).

## Setup

1. Install Python 3.9+ and Git (Node.js is optional, only for the JavaScript syntax check).
2. Clone the repo and install the libraries:
   ```bash
   git clone https://github.com/jaaa23/mapquest-enhanced.git
   cd mapquest-enhanced
   py -m pip install -r requirements.txt        # Windows
   python3 -m pip install -r requirements.txt   # Mac/Linux
   ```
3. Get a free key at <https://developer.mapquest.com/> (Manage Keys → Consumer Key).
4. Copy `.env.example` to `.env` and paste your key:
   ```
   MAPQUEST_KEY=your_key_here
   ```
   `.env` is in `.gitignore`, so the key never goes to GitHub or to the browser.
5. Optional: fill in `WEBEX_TOKEN` and `WEBEX_ROOM_ID` too, to post trip summaries to
   Webex (see [Webex trip summary (F9)](#webex-trip-summary-f9)).

## Run

```bash
py app.py          # Windows
python3 app.py     # Mac/Linux
```
Open <http://localhost:5000>. Press **Ctrl+C** in the terminal to stop.
While `app.py` runs in debug mode, saving a Python file restarts it automatically;
for HTML/CSS/JS changes just refresh the browser (Ctrl+F5 if the old version sticks).

## Webex trip summary (F9)

After every **successful** route, the server posts a short summary to the team's Webex room:

```
**Trip summary** · Manila → Pasig
Distance: 12.3 km · Time: 00:35:10 · Arrive: 03:45 PM
Fuel: 1.03 L (₱66.95)
```

A trip with stops (F6) lists them in order on the first line: `Manila → Makati → Pasig`.
Arrival and fuel are left out when they are not known. Errors (bad location, missing
location, no internet) are never posted.

**Set it up:**

1. Create a bot at <https://developer.webex.com/my-apps> (Create a New App → Create a Bot)
   and copy its **bot access token**. It is shown only once.
2. In the Webex app, open the team space and add the bot by its username
   (`something@webex.bot`): People → Add people.
3. Get the room ID. The bot only sees spaces it was added to:
   ```bash
   curl -H "Authorization: Bearer YOUR_BOT_TOKEN" https://webexapis.com/v1/rooms
   ```
   Copy the `id` of the space with the right `title`.
4. Add both to `.env` (never to `.env.example` or the code):
   ```
   WEBEX_TOKEN=your_bot_token
   WEBEX_ROOM_ID=your_room_id
   ```
5. Restart `py app.py` and get directions. The summary appears in the space.

**When it is not set up:** if `WEBEX_TOKEN` or `WEBEX_ROOM_ID` is empty, nothing is posted
and no request is made. The directions work exactly as before. This is what happens in CI.
If Webex is slow or down, the summary is skipped after at most 5 seconds and a warning is
logged in the terminal (without the token). The page still gets its directions.

**Known limitation:** the locations are posted as typed, so characters such as `*` or `_` in
a location name may change the Markdown formatting in Webex.

## Tests

Run the automated API and insight tests from the repository root (the tests import
`app.py` from there). They mock the MapQuest and Webex calls and use a temporary history
file, so they need no API key, no internet and no `.env`, and they never post to the real
Webex room:

```bash
py -m unittest discover -s tests -v        # Windows
python3 -m unittest discover -s tests -v   # Mac/Linux
```

Check the JavaScript files for syntax errors (needs Node.js):

```bash
node --check static/js/form.js
node --check static/js/history.js
node --check static/js/layout.js
node --check static/js/map.js
node --check static/js/results.js
```

The checks cover multiple stops (order in the URL, blank stops dropped, the 3-stop limit,
steps from every leg, history without stops), the route map (the image reply, the same route
with its options and stops, error replies, the API key never reaching the browser), the Webex
summary (sent only after a successful route, with its stops), the fastest vs shortest
comparison (both route types asked for, the numbers of each, one failure returning the error
format, no history saved and nothing sent to Webex), the Jenkins build notices (result icons,
short commit and link, skipped without credentials, never failing a build), valid and invalid
fuel inputs,
both MapQuest duration fields, road-warning flags, newest-first history and CSV headers, route
option unit conversion, defaults and URL parameters, successful history saving, invalid-route
and missing-location errors, and network failures. For the live demo, also test one route with
fuel inputs filled in, one route with fuel inputs blank, a route with road warnings if available,
an invalid place, and selecting a recent trip to run it again.

## CI/CD pipeline

GitHub Actions runs the workflow in [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
on **every push to any branch** and on **every pull request into `main`**. If you push again
while a run is still going on the same branch or PR, the older run is cancelled.

The single job, `test`, runs on Ubuntu with Python 3.11 and Node 20 and checks:

1. **flake8**: syntax errors and undefined names only (no style rules); `original/` is skipped.
2. **Unit tests**: `python -m unittest discover -s tests -v` from the repository root.
3. **JavaScript syntax**: `node --check` on every file in `static/js/`.

The tests mock the MapQuest and Webex calls, so the pipeline needs **no API key, no secrets
and no internet**.

**Merging into `main`** is blocked until the `test` check passes **and** one teammate approves
the pull request.

**If a run fails:**

1. Open the **Actions** tab on GitHub (or click the red ✗ next to the commit or in the PR)
   and open the failed run.
2. Click the `test` job and expand the red step to see the error.
3. For test failures, download the **test-results** artifact from the run's summary page
   (kept for 7 days). It holds the full unittest output.
4. Run the same commands locally (see [Tests](#tests)), fix the problem and push again;
   the pipeline reruns automatically.

### Jenkins pipeline (TKT-502)

[`Jenkinsfile`](Jenkinsfile) runs the **same checks as GitHub Actions** on a Jenkins server on a
team member's computer. Jenkins checks GitHub **every minute** (Poll SCM) and starts a build for
each new commit on `main`. GitHub cannot send webhooks to a computer on a home network, so
polling is used instead.

| Stage | What it does |
|-------|--------------|
| Checkout | Jenkins checks out the commit and prints its hash (match it with GitHub). |
| Install | Creates `.venv` and installs `requirements.txt` and flake8. |
| Lint | flake8 with the same rules as `ci.yml` (`.venv` is skipped too). |
| Test | `python -m unittest discover -s tests -v`; the report is saved as `test-results.txt`. |
| JS syntax | `node --check` on every file in `static/js/`. |
| Post | Prints and archives `test-results.txt`, then posts the result to Webex (TKT-503). |

Every command has a Windows (`bat`) and a Linux/Mac (`sh`) form, so the same file works on both.
A build stops after 10 minutes, and only one build runs at a time. Jenkins uses the Python and
Node.js installed on its computer, so their versions can differ from GitHub Actions
(Python 3.11, Node 20).

**Run Jenkins locally (Windows):**

1. Install **Java 21** (Eclipse Temurin JDK 21). Current Jenkins LTS versions need Java 21 or 25.
2. Install **Jenkins LTS** with the Windows installer. Keep port 8080 and let it run as a service.
3. Open <http://localhost:8080>, paste the password from
   `C:\WINDOWS\system32\config\systemprofile\AppData\Local\Jenkins\.jenkins\secrets\initialAdminPassword`, choose
   **Install suggested plugins** (includes Pipeline, Git and Credentials Binding) and create
   an admin user. Jenkins runs as the LocalSystem service, so its home folder is under the
   system profile. Open the file as administrator.
4. Make sure **Git** and **Node.js** are installed for all users, and that **Python 3.11** is
   installed. The Jenkins service does not see programs that are only on your own user PATH.
   If the Install stage says Python was not found, add a global variable in **Manage Jenkins →
   System → Global properties → Environment variables**: name `PYTHON`, value the full path to
   `python.exe` (for example
   `C:\Users\<you>\AppData\Local\Programs\Python\Python311\python.exe`). Python installed only
   for one user is fine if `PYTHON` points to it.
5. **New Item → Pipeline**, name `mapquest-enhanced`. Under **Pipeline** choose
   **Pipeline script from SCM**, SCM **Git**, repository
   `https://github.com/jaaa23/mapquest-enhanced.git`, branch `*/main`, script path `Jenkinsfile`.
   Save, then click **Build Now** once (Jenkins reads the poll trigger from the first build).
6. Push a commit to `main`. Within about a minute a new build starts by itself.

### Jenkins build notices in Webex (TKT-503)

At the end of every build, `ci_notify.py` posts the result to the same Webex room as the trip
summaries:

```
✅ **Jenkins build #12 passed** · mapquest-enhanced
Commit `abc1234` · [Open build](http://localhost:8080/job/mapquest-enhanced/12/)
```

The **Open build** link points to `localhost`, so it opens only on the Jenkins computer.

A failed build shows ❌ and "failed"; an aborted or unstable build shows ⚠️. If Install fails
before the Python environment is ready, no notice is sent; the console shows why.

**Set it up:** in **Manage Jenkins → Credentials → System → Global credentials → Add
Credentials**, add two **Secret text** credentials: ID `webex-token` with the bot token, and
ID `webex-room-id` with the room ID (the same values as in `.env`, see
[Webex trip summary](#webex-trip-summary-f9)). Jenkins hides them in the console log.

If the credentials are missing or Webex is down, the notice is skipped and the build result
does not change: the script always exits with code 0.

**Test it without Jenkins** (uses your `.env`):

```bash
py ci_notify.py SUCCESS
py ci_notify.py FAILURE
```

### GitHub Actions, Jenkins and CircleCI

| | GitHub Actions | Jenkins | CircleCI |
|---|---|---|---|
| Where it runs | GitHub's servers | Our own computer (self-hosted) | CircleCI's servers |
| Configuration | `.github/workflows/ci.yml` in the repo | `Jenkinsfile` in the repo, job set up in the Jenkins web page | `.circleci/config.yml` in the repo |
| Starts a build | Every push and pull request (built into GitHub) | Polls GitHub every minute (or a webhook if Jenkins is reachable from the internet) | Every push (needs a CircleCI account linked to GitHub) |
| Cost for this project | Free for public repositories | Free, but needs a computer that stays on | Free tier with monthly limits |
| How we use it | The required `test` check that can block a merge | Builds every commit to `main` and posts the result to Webex | Not used |

## Entering locations

Use the full name and the city. MapQuest may place a short name somewhere else, sometimes
without any error, so check that the route starts and ends where you expect.

| You type | MapQuest finds | Result |
|----------|----------------|--------|
| `University of Santo Tomas, Manila` | The university, in Manila | Correct |
| `UST, Manila` | UST Dr, Caloocan | Wrong place, no error |
| `UST` | Vustsye, Belarus | Error 402 for a trip within the Philippines |

## Project structure

| File | What it does |
|------|--------------|
| `app.py` | Flask server: serves the page and the endpoints below. |
| `mapquest_api.py` | Builds the request URLs and calls MapQuest (directions and the route map image). No output. |
| `insights.py` | Extra info from the route: warnings, arrival time, fuel cost, trip history. |
| `webex_api.py` | Formats the trip summary and posts it to the team's Webex room (F9). Never raises. |
| `ci_notify.py` | Posts a Jenkins build result to the team's Webex room (TKT-503). Never fails a build. |
| `Jenkinsfile` | The Jenkins pipeline: the same checks as GitHub Actions on every commit to `main` (TKT-502). |
| `config.py` | Loads the API key and the optional Webex settings from `.env`, and constants. |
| `templates/index.html` | The page structure. |
| `static/css/style.css` | The page styling. |
| `static/js/form.js` | Reads and checks the form, calls `/api/directions`. |
| `static/js/map.js` | The interactive Leaflet map: tiles, route line, pins, Fit route (TKT-523). |
| `static/js/layout.js` | The panels around the map: tabs, New route, collapsed form, snapshot size (TKT-523). |
| `static/js/results.js` | Draws the summary, warnings, route map and steps; shows errors. |
| `static/js/history.js` | Loads, shows and clears recent trips through `/api/history`. |
| `original/` | The unchanged lab code, for comparison. |

## API contract (between the page and app.py)

Keep these formats the same, or agree on a change with the whole team first.

**`POST /api/directions`** – request body:
```json
{"orig": "Manila", "dest": "Pasig", "stops": ["Makati"],
 "unit": "k", "routeType": "fastest", "avoids": ["Toll Road"], "kmPerLiter": "12", "fuelPrice": "65"}
```
`stops` (optional, F6): up to 3 places to pass through between `orig` and `dest`, in order.
Each one is sent to MapQuest as an extra `to`, before the destination. Blank stops are
dropped. More than 3 stops, or `stops` that is not a list, returns HTTP 400 with
`"status": null` and a message. Trip history still saves only `orig` and `dest`.
`unit`: `k` or `m`. `routeType`: `fastest`, `shortest`, `pedestrian`, `bicycle`.
`avoids`: any of `Toll Road`, `Limited Access`.
The server replaces a missing or unknown `unit` with `k` and `routeType` with `fastest`,
and drops any other `avoids` values.

Success reply:
```json
{"ok": true,
 "summary": {"from": "...", "stops": ["..."], "to": "...", "duration": "00:49:29", "distance": 61.32,
             "unit": "km", "fuelLiters": 5.11, "fuelCost": 332.15, "arrival": "03:45 PM"},
 "warnings": ["Toll roads", "Bridges"],
 "steps": [{"n": 1, "narrative": "Start out going north on ...", "distance": 1.28}],
 "map": {"shape": [[14.5995, 120.9842], [14.5764, 121.0851]],
         "points": [{"label": "Start", "name": "Manila", "lat": 14.5995, "lng": 120.9842},
                    {"label": "Stop 1", "name": "Makati", "lat": 14.5547, "lng": 121.0244},
                    {"label": "Destination", "name": "Pasig", "lat": 14.5764, "lng": 121.0851}]},
 "webexSent": true}
```
`webexSent` (F9) is `true` only when the trip summary was posted to the Webex room, and
`false` when Webex is not configured, can't be reached or fails. The page then shows a green
"Sent to Webex" badge (`#webex-badge`, class `badge badge-ok`) in the Webex card, or "Not sent".
`stops` is the cleaned list that was sent (`[]` when there are none). With stops, MapQuest
returns one leg per part of the trip, and `steps` joins the steps of every leg into one
numbered list. `fuelLiters`, `fuelCost` and `arrival` may be `null`. MapQuest no longer returns
`fuelUsed`, so fuel is estimated as distance in km ÷ the car's km per liter.

`map` (TKT-523) is for the interactive map. `shape` is the route line as `[lat, lng]` pairs, from
MapQuest's `fullShape` option; a long route is thinned to at most 2000 points, keeping the first
and the last. `points` holds the start, the stops in order and the destination, named as the user
typed them; a place without coordinates is left out. If MapQuest sends no shape, both lists are
empty and the reply is still `"ok": true`.

Error reply (HTTP 400 or 502):
```json
{"ok": false, "status": 402, "message": "We couldn't find a route. ..."}
```

**`POST /api/compare`** (TKT-505) – the fastest and the shortest route for the same trip,
side by side. Same request body as `POST /api/directions`; `routeType` is ignored because
Flask asks MapQuest twice, once with `fastest` and once with `shortest`, using the same
`unit`, `avoids` and `stops`. Nothing is saved to the trip history and nothing is posted to
Webex. Success reply (`fuelLiters` and `fuelCost` may be `null`, as in the summary):
```json
{"ok": true,
 "fastest":  {"distance": 61.32, "unit": "km", "duration": "00:49:29", "fuelLiters": 5.11, "fuelCost": 332.15},
 "shortest": {"distance": 55.80, "unit": "km", "duration": "01:02:10", "fuelLiters": 4.65, "fuelCost": 302.25}}
```
Errors use the same format and HTTP codes as `POST /api/directions`. If either route fails,
the whole reply is that error.

**`GET /api/map?orig=...&dest=...&stops=...&routeType=...&avoids=...`** – the route drawn as
a map image (F7). The page uses it as an `<img src>`. `stops`, `routeType` and `avoids` are
optional, with the same rules as above (repeat `stops` and `avoids` for each one, stops in
order). Flask first asks for the route,
then asks the MapQuest Static Map API to draw that exact route, zoomed so the whole path
fits. Both calls happen on the server, so the API key never reaches the browser.

Success reply: the image itself (HTTP 200, `image/jpeg`).

Error replies (JSON): HTTP 400 when `orig` or `dest` is missing or there are more than
3 stops, HTTP 502 when MapQuest
can't be reached, finds no route, or doesn't send an image:
```json
{"ok": false, "status": null, "message": "MapQuest could not draw a map for this route."}
```
The page hides the map when it fails; the directions still show.

**`GET /api/history`** – reply:
```json
{"trips": [{"date": "2026-11-03 14:05", "from": "...", "to": "...",
            "distance": 61.32, "duration": "00:49:29"}]}
```

**`DELETE /api/history`** – deletes all saved trips. Success reply:
```json
{"ok": true}
```
Error reply (HTTP 500), for example when `trip_history.csv` is open in another program:
```json
{"ok": false, "status": null, "message": "Could not clear the trips. ..."}
```

## Page element IDs

The JavaScript looks these up, so keep them in `index.html` even when restyling:
`route-form`, `orig`, `dest`, `unit`, `route-type`, `avoid-tolls`, `avoid-highways`,
`km-per-liter`, `fuel-price`, `submit-btn`, `error-box`, `results`, `summary`, `warnings`,
`steps`, `history`, `clear-history-btn`, `stops-list`, `add-stop-btn`, `map-box`, `route-map`.
`results.js` adds `webex-badge` inside `#webex-status` (the Webex card) when `webexSent` is true.
The stop boxes are made by `form.js`: their ids are `stop-1` to `stop-3` and they have the
`stop-input` class.
`form.js` also looks up the `.results-column` class (to scroll back to the results), so keep it too.
`results.js` also uses `compare-btn`, `compare-table`, `compare-rows` and `compare-empty` (TKT-505: the
"Compare fastest vs shortest" button, its table and the note shown without a driving trip, in the Compare tab).

Added with the map dashboard (TKT-523), used by `map.js`, `layout.js` and `results.js`:
`map`, `basemap-light`, `basemap-streets`, `fit-route-btn`, `zoom-slot`, `left-panel`, `right-panel`,
`toggle-form-btn`, `toggle-panels-btn`, `form-summary`, `edit-route-btn`, `new-route-btn`,
`step-bars`, `insights`, `steps-empty`, `snapshot-card`, `snapshot-expand-btn`, `webex-status`,
`tab-steps`, `tab-history`, `tab-compare`, `panel-steps`, `panel-history`, `panel-compare`.
Leaflet's `<script>` must stay before `map.js`, and `map.js` and `layout.js` before `results.js`.

## Shared CSS classes

Defined in `static/css/style.css` (section 6) for the JavaScript to add or remove:

| Class | Use it on | Example |
|-------|-----------|---------|
| `.stats` + `.stat` | Fuel numbers in the insights card (F4). `.stat` holds a `.stat-value` and a `.stat-label`; put several in a `.stats` grid. | `<div class="stat"><span class="stat-value">5.11 L</span><span class="stat-label">Estimated fuel</span></div>` |
| `.badge` | Road warnings (F4). Amber by default; add `.badge-info` (blue) or `.badge-ok` (green). Add `.segment` to show it as a label over a colored bar. | `<span class="badge">Toll roads</span>` |
| `.input-error` | An input or select that failed a check (F1). Optional message under it with `.error-text`. | `input.classList.add("input-error")` |
| `.loading` | While waiting for the server (F1). On the button it shows a spinner (also set `disabled`); on other elements it fades the old content. | `button.classList.add("loading")` |
| `.history-row` | A clickable trip in the History tab (F1, defined in section 5). | `row.className = "history-row"` |

Show and hide elements with the `hidden` attribute, as the JavaScript does now; the CSS
makes sure `hidden` always wins.

## MapQuest status codes handled

| Code | Meaning |
|------|---------|
| 0 | Success |
| 401 | Invalid API key (an HTTP status with a plain-text reply) |
| 402 | Invalid location (or no route between them) |
| 611 | Missing one or both locations |
| other | See <https://developer.mapquest.com/documentation/directions-api/status-codes> |

## How we work (Git workflow)

- `main` is protected: changes go in through pull requests only.
- One branch per feature: `feature/form-history` (Miguel), `feature/api-backend` (Jarrel),
  `feature/layout-style` (Justine), `feature/insights-results` (Angelo).
  Bug fixes use `fix/<short-name>`.
- Every PR needs one approving review before it is merged.

## How to continue this project

See [`BACKLOG.md`](BACKLOG.md). Server logic goes in `app.py` / `mapquest_api.py`,
calculations in `insights.py`, and page changes in `templates/` and `static/`.

## Team

| Member | Role |
|--------|------|
| Inciong, Miguel Lorenzo | Scrum Leader / Project Manager |
| Pituk, Carlos Jarrel | GitHub Admin / Integrator |
| Sison, Justine Nicole | UI Lead / Presentation Lead |
| Ysibido, Angelo Kyan | QA Lead |
