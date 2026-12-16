/*
  history.js - Shows the most recent trips under "Recent trips".
  Owner: Miguel (F1 - form, input checks and history)

  Data comes from GET /api/history (see README.md, "API contract").
  Clicking a trip (or pressing Enter on it) gets its directions again,
  using planAgain() from form.js.
  The Clear history button deletes every saved trip through DELETE /api/history.
  It is disabled while there is nothing to clear.

  Always use textContent (not innerHTML) for trip text, because the
  locations were typed by a user.
*/

const clearBtn = document.getElementById("clear-history-btn");

// Most rows the History tab has room for. The server may send fewer.
const MAX_HISTORY_ROWS = 7;

// Small car for the middle of the dotted line. Fixed markup, with no trip text in it.
const CAR_ICON =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 11l1.5-4.5A2 2 0 0 1 8.4 5h7.2a2 2 0 0 1 1.9 1.5L19 11' +
  'a2 2 0 0 1 2 2v5h-3v-2H6v2H3v-5a2 2 0 0 1 2-2zm2.2 0h9.6l-1-3.5H8.2z"/></svg>';

let hasTrips = false;

async function loadHistory() {
  const box = document.getElementById("history");
  try {
    const response = await fetch("/api/history");
    const data = await response.json();
    const trips = Array.isArray(data.trips) ? data.trips : [];

    box.innerHTML = "";
    setHasTrips(trips.length > 0);
    if (trips.length === 0) {
      box.textContent = "No trips yet.";
      return;
    }
    box.appendChild(buildHistoryList(trips.slice(0, MAX_HISTORY_ROWS)));
  } catch (err) {
    setHasTrips(false);
    box.textContent = "Could not load trip history.";
  }
}

function setHasTrips(value) {
  hasTrips = value;
  clearBtn.disabled = !value;
}

// Ask first, because cleared trips can't be brought back.
async function clearHistory() {
  if (!confirm("Clear all recent trips? This can't be undone.")) return;

  clearBtn.disabled = true;
  let message = "Could not clear the trips. Is app.py still running?";
  try {
    const response = await fetch("/api/history", { method: "DELETE" });
    const data = await response.json();
    if (data.ok) {
      await loadHistory();
      return;
    }
    message = data.message || message;
  } catch (err) {
    // Keep the "still running" message above.
  } finally {
    clearBtn.disabled = !hasTrips;
  }
  showHistoryError(message);
}

// Show a message under the trips, keeping the list and any results on screen.
function showHistoryError(message) {
  selectTab("history"); // the button is outside the tabs, so make sure the message is seen
  const box = document.getElementById("history");
  let note = box.querySelector(".error-text");
  if (!note) {
    note = document.createElement("p");
    note.className = "error-text";
    box.appendChild(note);
  }
  note.textContent = message;
}

// Build the list of trips (newest first, as the server sends them).
// Each row is a button, so the mouse and the keyboard both work.
function buildHistoryList(trips) {
  const list = document.createElement("ul");
  list.id = "history-table";

  trips.forEach((trip, i) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "history-row";
    row.title = `Plan ${trip.from} → ${trip.to} again`;
    row.addEventListener("click", () => planAgain(trip));

    const top = addSpan(row, "trip-top");
    addSpan(top, "trip-number", `#${String(i + 1).padStart(2, "0")}`);
    addSpan(top, "trip-status", "Saved");

    const line = addSpan(row, "trip-line");
    addSpan(line, "trip-from", trip.from);
    addSpan(line, "trip-path").innerHTML = CAR_ICON;
    addSpan(line, "trip-to", trip.to);

    addSpan(row, "trip-meta", `${trip.date} · ${trip.duration} · Distance ${trip.distance}`);

    const item = document.createElement("li");
    item.appendChild(row);
    list.appendChild(item);
  });

  return list;
}

function addSpan(container, className, text) {
  const span = document.createElement("span");
  span.className = className;
  if (text !== undefined) span.textContent = text;
  container.appendChild(span);
  return span;
}

clearBtn.addEventListener("click", clearHistory);

// Load the history once when the page opens.
loadHistory();
