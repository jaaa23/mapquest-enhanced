# MapQuest Directions – Enhanced

A Python command-line app that asks for a starting location and a destination,
calls the **MapQuest Directions API**, and shows the trip summary and
turn-by-turn directions.

It starts from the final code of Cisco DEVASC **Lab 4.9.2 – Integrate a REST API
in a Python Application** (kept in `original/`) and adds team-built enhancements.

## Features

| # | Feature | Owner | Status |
|---|---------|-------|--------|
| F1 | Menu, settings, input validation, network error handling | Member 1 | In progress |
| F2 | API options: km/miles, route type, avoid tolls/highways; API key hidden | Member 2 | In progress |
| F3 | Colored output and tables (`rich`) | Member 3 | In progress |
| F4 | Trip insights: road warnings, arrival time, fuel cost, trip history | Member 4 | In progress |

## Setup

1. Install Python 3.8+ and Git.
2. Clone the repo and install the libraries:
   ```bash
   git clone https://github.com/<owner>/mapquest-enhanced.git
   cd mapquest-enhanced
   pip install -r requirements.txt
   ```
3. Get a free key at <https://developer.mapquest.com/> (Manage Keys → Consumer Key).
4. Copy `.env.example` to `.env` and paste your key:
   ```
   MAPQUEST_KEY=your_key_here
   ```
   `.env` is in `.gitignore`, so the key never goes to GitHub.

## Run

```bash
python3 main.py
```
Type `q` or `quit` to exit.

## Project structure

| File | What it does |
|------|--------------|
| `main.py` | Entry point. User input, menu and main loop. |
| `mapquest_api.py` | Builds the request URL and calls the API. No printing. |
| `display.py` | All on-screen output. |
| `insights.py` | Extra info computed from the route (warnings, ETA, cost, history). |
| `config.py` | Loads the API key and constants. |
| `original/` | The unchanged lab code, for comparison. |

## MapQuest status codes handled

| Code | Meaning |
|------|---------|
| 0 | Success |
| 402 | Invalid location (or no route between them) |
| 611 | Missing one or both locations |
| other | See <https://developer.mapquest.com/documentation/directions-api/status-codes> |

## How we work (Git workflow)

- `main` is protected: changes go in through pull requests only.
- One branch per feature: `feature/input-menu`, `feature/api-options`,
  `feature/ui-rich`, `feature/trip-insights`. Bug fixes use `fix/<short-name>`.
- Every PR needs one approving review before the integrator merges it.

## How to continue this project

See the backlog in [`BACKLOG.md`](BACKLOG.md). To add a feature: create a branch,
put API logic in `mapquest_api.py`, screen output in `display.py`, and wire it
up in `main.py`.

## Team

| Member | Role |
|--------|------|
| Member 1 | Scrum Leader / Project Manager |
| Member 2 | GitHub Admin / Integrator |
| Member 3 | UI Developer / Presentation lead |
| Member 4 | Data Developer / QA lead |
