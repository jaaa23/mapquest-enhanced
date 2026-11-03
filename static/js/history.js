/*
  history.js - Shows the most recent trips under "Recent trips".
  Owner: Miguel (F1 - form, input checks and history)

  Data comes from GET /api/history (see README.md, "API contract").
*/

async function loadHistory() {
  const box = document.getElementById("history");
  try {
    const response = await fetch("/api/history");
    const data = await response.json();

    box.innerHTML = "";
    if (data.trips.length === 0) {
      box.textContent = "No trips yet.";
      return;
    }

    // TODO (F1, Miguel): show this as a small table, and let the user click a
    // past trip to fill the form with it again.
    data.trips.forEach((t) => {
      const p = document.createElement("p");
      p.textContent = `${t.date}: ${t.from} → ${t.to} (${t.distance}, ${t.duration})`;
      box.appendChild(p);
    });
  } catch (err) {
    box.textContent = "Could not load trip history.";
  }
}

// Load the history once when the page opens.
loadHistory();
