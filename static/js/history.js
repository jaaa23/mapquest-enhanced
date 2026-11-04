/*
  history.js - Shows the most recent trips under "Recent trips".
  Owner: Miguel (F1 - form, input checks and history)

  Data comes from GET /api/history (see README.md, "API contract").
  Clicking a trip (or pressing Enter on it) gets its directions again,
  using planAgain() from form.js.
  The Clear button deletes every saved trip through DELETE /api/history.

  Always use textContent (not innerHTML) for trip text, because the
  locations were typed by a user.
*/

const clearBtn = document.getElementById("clear-history-btn");

const HISTORY_COLUMNS = [
  { title: "Date", key: "date" },
  { title: "From", key: "from" },
  { title: "To", key: "to" },
  { title: "Distance", key: "distance" },
  { title: "Duration", key: "duration" },
];

async function loadHistory() {
  const box = document.getElementById("history");
  try {
    const response = await fetch("/api/history");
    const data = await response.json();
    const trips = Array.isArray(data.trips) ? data.trips : [];

    box.innerHTML = "";
    clearBtn.hidden = trips.length === 0;
    if (trips.length === 0) {
      box.textContent = "No trips yet.";
      return;
    }
    box.appendChild(buildHistoryTable(trips));
  } catch (err) {
    clearBtn.hidden = true;
    box.textContent = "Could not load trip history.";
  }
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
    clearBtn.disabled = false;
  }
  showHistoryError(message);
}

// Show a message under the trips table, keeping the table and any results on screen.
function showHistoryError(message) {
  const box = document.getElementById("history");
  let note = box.querySelector(".error-text");
  if (!note) {
    note = document.createElement("p");
    note.className = "error-text";
    box.appendChild(note);
  }
  note.textContent = message;
}

// Build a small table with one row per trip (newest first, as the server sends them).
function buildHistoryTable(trips) {
  const table = document.createElement("table");
  table.id = "history-table";

  const caption = document.createElement("caption");
  caption.textContent = "Click a trip to plan it again.";
  table.appendChild(caption);

  const headRow = table.createTHead().insertRow();
  HISTORY_COLUMNS.forEach((col) => {
    const th = document.createElement("th");
    th.textContent = col.title;
    headRow.appendChild(th);
  });

  const body = table.createTBody();
  trips.forEach((trip) => {
    const row = body.insertRow();
    row.className = "history-row";
    HISTORY_COLUMNS.forEach((col) => {
      const value = trip[col.key];
      row.insertCell().textContent = value === undefined || value === null ? "" : value;
    });

    // Make the row work like a button, for the mouse and the keyboard.
    row.tabIndex = 0;
    row.setAttribute("role", "button");
    row.title = `Plan ${trip.from} → ${trip.to} again`;
    row.addEventListener("click", () => planAgain(trip));
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        planAgain(trip);
      }
    });
  });

  return table;
}

clearBtn.addEventListener("click", clearHistory);

// Load the history once when the page opens.
loadHistory();
