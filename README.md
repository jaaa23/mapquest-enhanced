# MapQuest Directions – Web

A local web app that gives turn-by-turn directions between two places using the
**MapQuest Directions API**. A Python **Flask** server talks to MapQuest and keeps
the API key private; the page is plain **HTML, CSS and JavaScript**.

It starts from the final code of Cisco DEVASC **Lab 4.9.2 – Integrate a REST API
in a Python Application** (kept unchanged in `original/`) and adds team-built
enhancements.

## Features

| # | Feature | Owner | Main files | Status |
|---|---------|-------|------------|--------|
| F1 | Trip form: input checks, loading state, avoid options, trip history panel | Miguel | `static/js/form.js`, `static/js/history.js` | In progress |
| F2 | API options (km/miles, route type, avoid tolls/highways) and the Flask backend | Jarrel | `mapquest_api.py`, `app.py` | In progress |
| F3 | Page layout and styling | Justine | `templates/index.html`, `static/css/style.css` | In progress |
| F4 | Trip insights (warnings, arrival time, fuel cost, history file) and results display | Angelo | `insights.py`, `static/js/results.js` | In progress |

## Setup

1. Install Python 3.8+ and Git.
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

## Run

```bash
py app.py          # Windows
python3 app.py     # Mac/Linux
```
Open <http://localhost:5000>. Press **Ctrl+C** in the terminal to stop.
While `app.py` runs in debug mode, saving a Python file restarts it automatically;
for HTML/CSS/JS changes just refresh the browser (Ctrl+F5 if the old version sticks).

## Project structure

| File | What it does |
|------|--------------|
| `app.py` | Flask server: serves the page and the two JSON endpoints below. |
| `mapquest_api.py` | Builds the request URL and calls MapQuest. No output. |
| `insights.py` | Extra info from the route: warnings, arrival time, fuel cost, trip history. |
| `config.py` | Loads the API key from `.env` and constants. |
| `templates/index.html` | The page structure. |
| `static/css/style.css` | The page styling. |
| `static/js/form.js` | Reads and checks the form, calls `/api/directions`. |
| `static/js/results.js` | Draws the summary, warnings and steps; shows errors. |
| `static/js/history.js` | Loads and shows recent trips from `/api/history`. |
| `original/` | The unchanged lab code, for comparison. |

## API contract (between the page and app.py)

Keep these formats the same, or agree on a change with the whole team first.

**`POST /api/directions`** – request body:
```json
{"orig": "Washington, D.C.", "dest": "Baltimore, Md",
 "unit": "k", "routeType": "fastest", "avoids": ["Toll Road"], "kmPerLiter": "12", "fuelPrice": "65"}
```
`unit`: `k` or `m`. `routeType`: `fastest`, `shortest`, `pedestrian`, `bicycle`.
`avoids`: any of `Toll Road`, `Limited Access`.

Success reply:
```json
{"ok": true,
 "summary": {"from": "...", "to": "...", "duration": "00:49:29", "distance": 61.32,
             "unit": "km", "fuelLiters": 5.11, "fuelCost": 332.15, "arrival": "03:45 PM"},
 "warnings": ["Toll roads", "Bridges"],
 "steps": [{"n": 1, "narrative": "Start out going north on ...", "distance": 1.28}]}
```
`fuelLiters`, `fuelCost` and `arrival` may be `null`. MapQuest no longer returns
`fuelUsed`, so fuel is estimated as distance in km ÷ the car's km per liter.

Error reply (HTTP 400 or 502):
```json
{"ok": false, "status": 402, "message": "We couldn't find a route. ..."}
```

**`GET /api/history`** – reply:
```json
{"trips": [{"date": "2026-11-03 14:05", "from": "...", "to": "...",
            "distance": 61.32, "duration": "00:49:29"}]}
```

## Page element IDs

The JavaScript looks these up, so keep them in `index.html` even when restyling:
`route-form`, `orig`, `dest`, `unit`, `route-type`, `avoid-tolls`, `avoid-highways`,
`km-per-liter`, `fuel-price`, `submit-btn`, `error-box`, `results`, `summary`, `warnings`,
`steps`, `history`.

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
