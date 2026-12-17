# MapQuest Directions Web App

[![CI](https://github.com/jaaa23/mapquest-enhanced/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jaaa23/mapquest-enhanced/actions/workflows/ci.yml?query=branch%3Amain)

Demo video: (link will be added after upload)

![Main page after a search from Manila via Makati to Pasig, in km](docs/screenshot.jpg)

This is a local web app that gives turn-by-turn directions between two places using the
MapQuest Directions API. A Python Flask server talks to MapQuest and keeps the API key
private. The page is plain HTML, CSS and JavaScript.

## Final project

We started from the final code of Cisco DEVASC Lab 4.9.2 (Integrate a REST API in a Python
Application). The original code is still in `original/`. We turned it into a Flask web app,
then each member added enhancements. For the final exam we added a Jenkins pipeline that posts
its build results to Webex. Ideas we did not build are in [BACKLOG.md](BACKLOG.md).

## Features

| Feature | Owner | PR |
|---------|-------|----|
| F1 Trip form and history | Miguel | [#4](https://github.com/jaaa23/mapquest-enhanced/pull/4) |
| Clear history button | Jarrel | [#6](https://github.com/jaaa23/mapquest-enhanced/pull/6) |
| F2 API options and Flask backend | Jarrel | [#2](https://github.com/jaaa23/mapquest-enhanced/pull/2) |
| F3 Layout and styling | Justine | [#5](https://github.com/jaaa23/mapquest-enhanced/pull/5) |
| F4 Trip insights | Angelo | [commit 696b40b](https://github.com/jaaa23/mapquest-enhanced/commit/696b40b) |
| F5 GitHub Actions CI | Jarrel | [#8](https://github.com/jaaa23/mapquest-enhanced/pull/8) |
| F6 Multiple stops | Miguel | [#21](https://github.com/jaaa23/mapquest-enhanced/pull/21) |
| F7 Static route map | Justine | [#19](https://github.com/jaaa23/mapquest-enhanced/pull/19) |
| F8 Error-path tests | Angelo | [#22](https://github.com/jaaa23/mapquest-enhanced/pull/22) |
| F9 Webex trip summary | Jarrel | [#20](https://github.com/jaaa23/mapquest-enhanced/pull/20) |
| TKT-501 Cleanup (line endings) | Jarrel | [#46](https://github.com/jaaa23/mapquest-enhanced/pull/46) |
| TKT-502/503 Jenkins pipeline and Webex build notices | Jarrel | [#47](https://github.com/jaaa23/mapquest-enhanced/pull/47) |
| TKT-504 Unit labels and Sent to Webex badge | Justine | [#49](https://github.com/jaaa23/mapquest-enhanced/pull/49) |
| TKT-505 Fastest vs shortest | Justine | [#50](https://github.com/jaaa23/mapquest-enhanced/pull/50) |
| TKT-523 Leaflet map dashboard | Jarrel | [#51](https://github.com/jaaa23/mapquest-enhanced/pull/51) |

## Architecture

```mermaid
flowchart LR
    Browser --> Flask["Flask (app.py)"]
    Flask --> Directions["MapQuest Directions"]
    Flask --> StaticMap["MapQuest Static Map"]
    Flask --> Webex["Webex room"]
    GitHub --> Actions["GitHub Actions"]
    GitHub -->|poll every minute| Jenkins
    Jenkins --> Webex
```

The interactive map uses Leaflet from a CDN and OpenStreetMap tiles, so it needs no extra key.
If Leaflet can't load, the page shows the static route map (F7) instead.

## Setup

1. Install Python 3.9+ and Git. Node.js is optional (only for the JavaScript syntax check).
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
5. Optional: add the Webex settings too (see [Webex setup](#webex-setup)).

**Never commit `.env`.** It holds your keys. It is already in `.gitignore`.

## Run

```bash
py app.py          # Windows
python3 app.py     # Mac/Linux
```

Open <http://localhost:5000>. Press Ctrl+C in the terminal to stop. Saving a Python file
restarts the app by itself. For HTML, CSS or JS changes, refresh the browser (Ctrl+F5 if the
old version stays).

## Webex setup

After every successful route, the server posts a short summary to our Webex room:

```
**Trip summary** · Manila → Makati → Pasig
Distance: 12.3 km · Time: 00:35:10 · Arrive: 03:45 PM
Fuel: 1.03 L (₱66.95)
```

Stops are listed in order. Arrival and fuel are left out when they are not known. Errors are
never posted.

1. Create a bot at <https://developer.webex.com/my-apps> (Create a New App → Create a Bot)
   and copy its bot access token. It is shown only once.
2. In the Webex app, open the team space and add the bot by its username
   (`something@webex.bot`): People → Add people.
3. Get the room ID. The bot only sees spaces it was added to:
   ```bash
   curl -H "Authorization: Bearer YOUR_BOT_TOKEN" https://webexapis.com/v1/rooms
   ```
   Copy the `id` of the space with the right `title`.
4. Add both to `.env`, not to `.env.example` or the code:
   ```
   WEBEX_TOKEN=your_bot_token
   WEBEX_ROOM_ID=your_room_id
   ```
5. Restart `py app.py` and get directions. The summary appears in the space.

If `WEBEX_TOKEN` or `WEBEX_ROOM_ID` is empty, nothing is posted and the directions still work.
If Webex is slow or down, the app skips the summary after at most 5 seconds and logs a warning
without the token.

Known limitation: locations are posted as typed, so `*` or `_` in a name can change the
formatting in Webex.

## Tests

Run these from the repository root:

```bash
py -m unittest discover -s tests -v        # Windows
python3 -m unittest discover -s tests -v   # Mac/Linux
```

There are 88 tests in 9 files, all mocked, so no key or internet is needed.

Check the JavaScript files for syntax errors (needs Node.js):

```bash
node --check static/js/form.js
node --check static/js/history.js
node --check static/js/layout.js
node --check static/js/map.js
node --check static/js/results.js
```

## CI/CD pipeline

### GitHub Actions

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push to any branch and on
every pull request into `main`. A new push cancels the older run on the same branch or PR.
The job is called `test`. It uses Ubuntu, Python 3.11 and Node 20, and checks:

1. flake8: syntax errors and undefined names only. `original/` is skipped.
2. Unit tests: `python -m unittest discover -s tests -v`.
3. JavaScript syntax: `node --check` on every file in `static/js/`.

It needs no API key and no secrets.

If a run fails:

1. Open the Actions tab on GitHub and open the failed run.
2. Click the `test` job and expand the red step to see the error.
3. For test failures, download the `test-results` artifact from the run's summary page
   (kept for 7 days).
4. Run the same commands on your computer, fix the problem and push again.

### Jenkins

[`Jenkinsfile`](Jenkinsfile) runs the same checks on a Jenkins server on a team member's
computer. Jenkins checks GitHub every minute (Poll SCM) and builds new commits on `main`.
We use polling because GitHub can't send webhooks to a computer on a home network.

| Stage | What it does |
|-------|--------------|
| Checkout | Checks out the commit and prints its hash. |
| Install | Creates `.venv` and installs `requirements.txt` and flake8. |
| Lint | flake8 with the same rules as `ci.yml` (`.venv` is skipped too). |
| Test | Runs the unit tests and saves the report as `test-results.txt`. |
| JS syntax | `node --check` on every file in `static/js/`. |
| Post | Prints and archives `test-results.txt`, then posts the result to Webex. |

Every command has a Windows (`bat`) and a Linux/Mac (`sh`) form. A build stops after 10 minutes
and only one build runs at a time. Jenkins uses the Python and Node.js on its own computer, so
the versions can differ from GitHub Actions.

Jenkins setup on Windows:

1. Install Java 21 (Eclipse Temurin JDK 21). Current Jenkins LTS versions need Java 21 or 25.
2. Install Jenkins LTS with the Windows installer. Keep port 8080 and let it run as a service.
3. Open <http://localhost:8080> and paste the password from
   `C:\WINDOWS\system32\config\systemprofile\AppData\Local\Jenkins\.jenkins\secrets\initialAdminPassword`
   (open the file as administrator). Choose "Install suggested plugins", which includes
   Pipeline, Git and Credentials Binding, and create a Jenkins user.
4. Install Git and Node.js for all users, and Python 3.11. The Jenkins service does not see
   programs that are only on your own user PATH. If the Install stage says Python was not found,
   go to Manage Jenkins → System → Global properties → Environment variables and add `PYTHON`
   with the full path to `python.exe`, for example
   `C:\Users\<you>\AppData\Local\Programs\Python\Python311\python.exe`.
5. Choose New Item → Pipeline and name it `mapquest-enhanced`. Under Pipeline choose "Pipeline
   script from SCM", SCM Git, repository `https://github.com/jaaa23/mapquest-enhanced.git`,
   branch `*/main`, script path `Jenkinsfile`. Save, then click Build Now once so Jenkins reads
   the poll trigger.
6. Push a commit to `main`. A new build starts within about a minute.

### Build notices in Webex

At the end of every build, `ci_notify.py` posts the result to the same Webex room:

```
✅ **Jenkins build #12 passed** · mapquest-enhanced
Commit `abc1234` · [Open build](http://localhost:8080/job/mapquest-enhanced/12/)
```

A failed build shows ❌. An aborted or unstable build shows ⚠️. The link points to `localhost`,
so it opens only on the Jenkins computer. If Install fails before Python is ready, no notice is
sent and the console shows why.

To set it up, go to Manage Jenkins → Credentials → System → Global credentials → Add
Credentials. Add two "Secret text" credentials with the same values as in `.env`:

- ID `webex-token`: the bot token
- ID `webex-room-id`: the room ID

If they are missing or Webex is down, the notice is skipped and the build result does not
change. The script always exits with code 0.

To test it without Jenkins (uses your `.env` and posts to the real room):

```bash
py ci_notify.py SUCCESS
py ci_notify.py FAILURE
```

### GitHub Actions, Jenkins and CircleCI

| | GitHub Actions | Jenkins | CircleCI |
|---|---|---|---|
| Where it runs | GitHub's servers | Our own computer | CircleCI's servers |
| Configuration | `.github/workflows/ci.yml` | `Jenkinsfile`, plus a job set up in the Jenkins web page | `.circleci/config.yml` |
| Starts a build | Every push and pull request | Polls GitHub every minute (or a webhook if Jenkins has a public URL) | Every push (needs an account linked to GitHub) |
| Cost for this project | Free for public repositories | Free, but needs a computer that stays on | Free tier with monthly limits |
| How we use it | The required `test` check before a merge | Builds new commits on `main` and posts the result to Webex | Not used |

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
| `mapquest_api.py` | Builds the request URLs and calls MapQuest (directions and route map image). |
| `insights.py` | Warnings, arrival time, fuel cost and trip history. |
| `webex_api.py` | Formats the trip summary and posts it to Webex. |
| `ci_notify.py` | Posts a Jenkins build result to Webex. |
| `Jenkinsfile` | The Jenkins pipeline. |
| `config.py` | Loads the API key and Webex settings from `.env`, and constants. |
| `templates/index.html` | The page structure. |
| `static/css/style.css` | The page styling. |
| `static/js/form.js` | Reads and checks the form, calls `/api/directions`. |
| `static/js/map.js` | The Leaflet map: tiles, route line, pins, Fit route. |
| `static/js/layout.js` | The panels around the map: tabs, New route, collapsed form, snapshot size. |
| `static/js/results.js` | Draws the summary, warnings, route map and steps. Shows errors. |
| `static/js/history.js` | Loads, shows and clears recent trips through `/api/history`. |
| `tests/` | The unit tests. |
| `original/` | The unchanged lab code, for comparison. |

Trips are saved in `trip_history.csv` on your computer. Git ignores this file.

## API contract

These are the formats between the page and `app.py`. Agree with the whole team before changing
them.

### `POST /api/directions`

Request body:

```json
{"orig": "Manila", "dest": "Pasig", "stops": ["Makati"],
 "unit": "k", "routeType": "fastest", "avoids": ["Toll Road"], "kmPerLiter": "12", "fuelPrice": "65"}
```

| Field | Rules |
|-------|-------|
| `orig`, `dest` | Required. |
| `stops` | Optional, up to 3 places in order. Blank stops are dropped. More than 3, or not a list, returns HTTP 400 with `"status": null`. |
| `unit` | `k` or `m`. Anything else becomes `k`. |
| `routeType` | `fastest`, `shortest`, `pedestrian` or `bicycle`. Anything else becomes `fastest`. |
| `avoids` | Any of `Toll Road`, `Limited Access`. Other values are dropped. |
| `kmPerLiter`, `fuelPrice` | Optional, for the fuel estimate. |

Each stop is sent to MapQuest as an extra `to`, before the destination. Trip history saves only
`orig` and `dest`, not the stops.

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

- `summary.stops` is the cleaned list that was sent (`[]` when there are none).
- `fuelLiters`, `fuelCost` and `arrival` may be `null`. MapQuest no longer returns `fuelUsed`,
  so we estimate fuel as distance in km ÷ km per liter.
- `steps` joins the steps of every leg into one numbered list.
- `map.shape` is the route line as `[lat, lng]` pairs, from MapQuest's `fullShape` option. Long
  routes are thinned to at most 2000 points, keeping the first and the last.
- `map.points` holds the start, the stops in order and the destination, named as typed. A place
  without coordinates is left out. If MapQuest sends no shape, both lists are empty and the
  reply is still `"ok": true`.
- `webexSent` is `true` only when the summary was posted to Webex. The page then shows the green
  "Sent to Webex" badge (`#webex-badge`, class `badge badge-ok`). Otherwise it shows "Not sent".

Error reply (HTTP 400 or 502):

```json
{"ok": false, "status": 402, "message": "We couldn't find a route. ..."}
```

### `POST /api/compare`

Returns the fastest and the shortest route for the same trip. The request body is the same as
`POST /api/directions`, but `routeType` is ignored because Flask asks MapQuest for both. Nothing
is saved to the history or posted to Webex.

Success reply (`fuelLiters` and `fuelCost` may be `null`):

```json
{"ok": true,
 "fastest":  {"distance": 61.32, "unit": "km", "duration": "00:49:29", "fuelLiters": 5.11, "fuelCost": 332.15},
 "shortest": {"distance": 55.80, "unit": "km", "duration": "01:02:10", "fuelLiters": 4.65, "fuelCost": 302.25}}
```

Errors are the same as in `POST /api/directions`. If either route fails, the whole reply is that
error.

### `GET /api/map?orig=...&dest=...&stops=...&routeType=...&avoids=...`

Returns the route drawn as a map image (F7). The page uses it as an `<img src>`. `stops`,
`routeType` and `avoids` are optional, with the same rules as above. Repeat `stops` and `avoids`
for each value. Flask asks for the route first, then asks the MapQuest Static Map API to draw
that route, zoomed to fit. Both calls run on the server, so the key never reaches the browser.

Success reply: the image (HTTP 200, `image/jpeg`).

Error replies are JSON. HTTP 400 means `orig` or `dest` is missing or there are more than 3
stops. HTTP 502 means MapQuest can't be reached, finds no route or doesn't send an image:

```json
{"ok": false, "status": null, "message": "MapQuest could not draw a map for this route."}
```

If the map fails, the page hides it and still shows the directions.

### `GET /api/history`

Returns the saved trips, newest first:

```json
{"trips": [{"date": "2026-11-03 14:05", "from": "...", "to": "...",
            "distance": 61.32, "duration": "00:49:29"}]}
```

### `DELETE /api/history`

Deletes all saved trips. Success reply:

```json
{"ok": true}
```

Error reply (HTTP 500), for example when `trip_history.csv` is open in another program:

```json
{"ok": false, "status": null, "message": "Could not clear the trips. ..."}
```

## Page element IDs

The JavaScript looks these up, so keep them in `index.html` when restyling.

- Form: `route-form`, `orig`, `dest`, `stops-list`, `add-stop-btn`, `unit`, `route-type`,
  `avoid-tolls`, `avoid-highways`, `km-per-liter`, `fuel-price`, `submit-btn`, `error-box`
- Results: `results`, `summary`, `warnings`, `steps`, `map-box`, `route-map`
- History: `history`, `clear-history-btn`
- Compare: `compare-btn`, `compare-table`, `compare-rows`, `compare-empty`
- Map dashboard: `map`, `basemap-light`, `basemap-streets`, `fit-route-btn`, `zoom-slot`,
  `left-panel`, `right-panel`, `toggle-form-btn`, `toggle-panels-btn`, `form-summary`,
  `edit-route-btn`, `new-route-btn`, `step-bars`, `insights`, `steps-empty`, `snapshot-card`,
  `snapshot-expand-btn`, `webex-status`, `tab-steps`, `tab-history`, `tab-compare`,
  `panel-steps`, `panel-history`, `panel-compare`

Made by the JavaScript: `form.js` adds the stop boxes (`stop-1` to `stop-3`, class `stop-input`),
and `results.js` adds `webex-badge` inside `#webex-status` when `webexSent` is true.

`form.js` also needs the `.results-column` class to scroll back to the results. Leaflet's
`<script>` must stay before `map.js`, and `map.js` and `layout.js` before `results.js`.

## Shared CSS classes

Defined in `static/css/style.css` (section 6, except `.history-row` in section 5) for the
JavaScript to add or remove:

| Class | Use it on | Example |
|-------|-----------|---------|
| `.stats` + `.stat` | Fuel numbers in the insights card. `.stat` holds a `.stat-value` and a `.stat-label`. Put several in a `.stats` grid. | `<div class="stat"><span class="stat-value">5.11 L</span><span class="stat-label">Estimated fuel</span></div>` |
| `.badge` | Road warnings. Amber by default. Add `.badge-info` (blue) or `.badge-ok` (green). Add `.segment` to show it as a label over a colored bar. | `<span class="badge">Toll roads</span>` |
| `.input-error` | An input or select that failed a check. Optional message under it with `.error-text`. | `input.classList.add("input-error")` |
| `.loading` | While waiting for the server. On the button it shows a spinner (also set `disabled`). On other elements it fades the old content. | `button.classList.add("loading")` |
| `.history-row` | A clickable trip in the History tab. | `row.className = "history-row"` |

Show and hide elements with the `hidden` attribute. The CSS makes `hidden` always win.

## MapQuest status codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 401 | Invalid API key (an HTTP status with a plain-text reply) |
| 402 | Invalid location, or no route between them |
| 611 | Missing one or both locations |
| other | See <https://developer.mapquest.com/documentation/directions-api/status-codes> |

## Git workflow

We use GitHub flow:

- `main` is protected. Changes go in through pull requests.
- Each ticket gets its own branch: `feature/`, `fix/` or `docs/` plus a short name.
- Every PR needs the passing `test` check and a teammate's review.
- Anyone can review anyone's work, but not their own.

## Team

| Member | Role |
|--------|------|
| Inciong, Miguel Lorenzo | Scrum Leader / Project Manager |
| Pituk, Carlos Jarrel | GitHub Admin / Integrator |
| Sison, Justine Nicole | UI Lead / Presentation Lead / Recorder |
| Ysibido, Angelo Kyan | QA Lead |

Demo build check.
