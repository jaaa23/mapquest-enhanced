/*
  history.js - Shows the most recent trips under "Recent trips".
  Owner: Miguel (F1 - form, input checks and history)

  Data comes from GET /api/history (see README.md, "API contract").
  Clicking a trip (or pressing Enter on it) gets its directions again,
  using planAgain() from form.js.

  Always use textContent (not innerHTML) for trip text, because the
  locations were typed by a user.
*/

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
    if (trips.length === 0) {
      box.textContent = "No trips yet.";
      return;
    }
    box.appendChild(buildHistoryTable(trips));
  } catch (err) {
    box.textContent = "Could not load trip history.";
  }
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

// Load the history once when the page opens.
loadHistory();
