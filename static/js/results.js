/*
  results.js - Draws the server's reply on the page.
  Owner: Angelo (F4 - trip insights and results display)

  The reply format ("API contract") is written out in README.md.
  Always use textContent (not innerHTML) for text from the server or the user,
  so nobody can inject HTML into the page.
*/

// payload is the form body that got these results; the Compare button sends it again.
function showResults(data, payload = null) {
  const s = data.summary;
  const summary = document.getElementById("summary");
  summary.replaceChildren();
  // Trips with stops (F6) read "From Manila via Makati to Pasig".
  const stops = Array.isArray(s.stops) ? s.stops : [];
  const via = stops.length > 0 ? ` via ${stops.join(", ")}` : "";
  addLine(summary, `From ${s.from}${via} to ${s.to}`);

  const stats = document.createElement("div");
  stats.className = "stats";
  addStat(stats, "Distance", `${s.distance} ${s.unit}`);
  addStat(stats, "Duration", s.duration);
  if (s.arrival !== null) addStat(stats, "Estimated arrival", s.arrival);
  if (s.fuelLiters !== null) {
    addStat(stats, "Estimated fuel", `${Number(s.fuelLiters).toFixed(2)} L`);
  }
  if (s.fuelCost !== null) {
    addStat(stats, "Estimated fuel cost", `₱${Number(s.fuelCost).toFixed(2)}`);
  }
  summary.appendChild(stats);

  // F9 / TKT-504: the server says whether the trip summary reached the Webex room.
  if (data.webexSent === true) {
    const badge = document.createElement("span");
    badge.id = "webex-badge";
    badge.className = "badge badge-ok";
    badge.textContent = "Sent to Webex";
    summary.appendChild(badge);
  }

  const warnings = document.getElementById("warnings");
  warnings.replaceChildren();
  const roadWarnings = Array.isArray(data.warnings) ? data.warnings : [];
  if (roadWarnings.length === 0) {
    addBadge(warnings, "No road warnings reported", "badge badge-ok");
  } else {
    roadWarnings.forEach((warning) => addBadge(warnings, warning, "badge"));
  }

  const steps = document.getElementById("steps");
  steps.replaceChildren();
  (Array.isArray(data.steps) ? data.steps : []).forEach((step) => {
    const row = steps.insertRow();
    row.insertCell().textContent = step.n;
    row.insertCell().textContent = step.narrative;
    row.insertCell().textContent = `${step.distance} ${s.unit}`;
  });

  showMap(s.from, s.to, stops);
  resetCompare(payload);
  document.getElementById("results").hidden = false;
}

// Route map (F7, owner: Justine).
// The image comes from our own server (GET /api/map), which asks MapQuest for it,
// so the API key never reaches the browser. The route type and avoid options are
// sent too, and the stops (F6) in order, so the map shows the same route as the directions.
// The map stays hidden until the image has loaded, and stays hidden if it fails:
// the directions still work without it.
function showMap(orig, dest, stops = []) {
  const box = document.getElementById("map-box");
  const img = document.getElementById("route-map");
  const params = new URLSearchParams({ orig, dest });
  stops.forEach((stop) => params.append("stops", stop));
  params.append("routeType", document.getElementById("route-type").value);
  ["avoid-tolls", "avoid-highways"].forEach((id) => {
    const checkbox = document.getElementById(id);
    if (checkbox.checked) params.append("avoids", checkbox.value);
  });

  box.hidden = true;
  img.onload = () => { box.hidden = false; };
  img.onerror = () => { box.hidden = true; };
  img.alt = `Map of the route from ${orig} to ${dest}`;
  img.src = `/api/map?${params}`;
}

function hideMap() {
  const img = document.getElementById("route-map");
  img.onload = null;
  img.onerror = null;
  img.removeAttribute("src");
  document.getElementById("map-box").hidden = true;
}

function showError(message) {
  const box = document.getElementById("error-box");
  box.textContent = message;
  box.hidden = false;
  document.getElementById("results").hidden = true;
  hideMap();
}

function clearMessages() {
  document.getElementById("error-box").hidden = true;
}

function addLine(container, text) {
  const p = document.createElement("p");
  p.textContent = text;
  container.appendChild(p);
}

function addStat(container, label, value) {
  const stat = document.createElement("div");
  stat.className = "stat";

  const statValue = document.createElement("span");
  statValue.className = "stat-value";
  statValue.textContent = value;

  const statLabel = document.createElement("span");
  statLabel.className = "stat-label";
  statLabel.textContent = label;

  stat.append(statValue, statLabel);
  container.appendChild(stat);
}

function addBadge(container, text, className) {
  const badge = document.createElement("span");
  badge.className = className;
  badge.textContent = text;
  container.appendChild(badge);
}

// Compare fastest vs shortest (TKT-505).
// The button sends the trip that is on screen to POST /api/compare, which asks
// MapQuest for both route types (nothing is saved to the history or sent to Webex).
// The reply fills #compare-table with one column per route type.
const compareBtn = document.getElementById("compare-btn");
const COMPARE_TEXT = compareBtn.textContent;   // "Compare fastest vs shortest"
let compareTrip = null;                         // form body of the trip on screen

compareBtn.addEventListener("click", async () => {
  if (!compareTrip) return;
  const trip = compareTrip;
  clearMessages();
  setCompareLoading(true);
  try {
    const data = await requestDirections(trip, "/api/compare");
    if (trip !== compareTrip) return;   // a new trip was planned meanwhile
    if (data.ok) {
      showCompare(data);
    } else {
      showCompareError(data.message || "Could not compare the routes. Please try again.");
    }
  } catch (err) {
    if (trip === compareTrip) showCompareError(err.message);
  } finally {
    setCompareLoading(false);
  }
});

// A new trip is on screen: hide the old comparison and remember the new trip.
function resetCompare(payload) {
  compareTrip = payload;
  // The comparison only covers driving routes, so walking and bicycle trips don't get the button.
  compareBtn.hidden = !payload || ["pedestrian", "bicycle"].includes(payload.routeType);
  document.getElementById("compare-rows").replaceChildren();
  document.getElementById("compare-table").hidden = true;
}

function showCompare(data) {
  const rows = document.getElementById("compare-rows");
  rows.replaceChildren();
  const fastest = data.fastest;
  const shortest = data.shortest;
  const liters = (r) => (r.fuelLiters === null ? "—" : `${Number(r.fuelLiters).toFixed(2)} L`);
  const cost = (r) => (r.fuelCost === null ? "—" : `₱${Number(r.fuelCost).toFixed(2)}`);
  [
    ["Distance", (r) => `${r.distance} ${r.unit}`],
    ["Duration", (r) => r.duration],
    ["Estimated fuel", liters],
    ["Estimated fuel cost", cost],
  ].forEach(([label, format]) => {
    const row = rows.insertRow();
    row.insertCell().textContent = label;
    row.insertCell().textContent = format(fastest);
    row.insertCell().textContent = format(shortest);
  });
  document.getElementById("compare-table").hidden = false;
}

// Unlike showError, this keeps the directions on screen: only the comparison failed.
function showCompareError(message) {
  const box = document.getElementById("error-box");
  box.textContent = message;
  box.hidden = false;
  document.getElementById("compare-table").hidden = true;
  // The button is below the steps, so on a long route the error box is off screen.
  box.scrollIntoView({ block: "center" });
}

function setCompareLoading(isLoading) {
  compareBtn.disabled = isLoading;
  compareBtn.textContent = isLoading ? "Comparing..." : COMPARE_TEXT;
  compareBtn.classList.toggle("loading", isLoading);
}
