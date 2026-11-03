/*
  results.js - Draws the server's reply on the page.
  Owner: Angelo (F4 - trip insights and results display)

  The reply format ("API contract") is written out in README.md.
  Always use textContent (not innerHTML) for text from the server or the user,
  so nobody can inject HTML into the page.
*/

function showResults(data) {
  const s = data.summary;
  const summary = document.getElementById("summary");
  summary.innerHTML = ""; // clear old results (no user text here)

  // TODO (F4, Angelo): show this as a nicer summary card
  // (big distance and duration, arrival time, fuel liters and cost in ₱).
  addLine(summary, `From ${s.from} to ${s.to}`);
  addLine(summary, `Duration: ${s.duration}`);
  addLine(summary, `Distance: ${s.distance} ${s.unit}`);
  if (s.fuelLiters !== null) addLine(summary, `Fuel used: about ${s.fuelLiters} L`);
  if (s.fuelCost !== null) addLine(summary, `Fuel cost: ₱${s.fuelCost}`);
  if (s.arrival !== null) addLine(summary, `Arrive by: ${s.arrival}`);

  // TODO (F4, Angelo): show each warning as a small colored badge.
  const warnings = document.getElementById("warnings");
  warnings.innerHTML = "";
  data.warnings.forEach((w) => addLine(warnings, `⚠ ${w}`));

  const steps = document.getElementById("steps");
  steps.innerHTML = "";
  data.steps.forEach((step) => {
    const row = steps.insertRow();
    row.insertCell().textContent = step.n;
    row.insertCell().textContent = step.narrative;
    row.insertCell().textContent = `${step.distance} ${s.unit}`;
  });

  document.getElementById("results").hidden = false;
}

function showError(message) {
  const box = document.getElementById("error-box");
  box.textContent = message;
  box.hidden = false;
  document.getElementById("results").hidden = true;
}

function clearMessages() {
  document.getElementById("error-box").hidden = true;
}

// Small helper: add one line of text inside a container.
function addLine(container, text) {
  const p = document.createElement("p");
  p.textContent = text;
  container.appendChild(p);
}
