/*
  results.js - Draws the server's reply on the page.
  Owner: Angelo (F4 - trip insights and results display)

  The reply format ("API contract") is written out in README.md.
  Always use textContent (not innerHTML) for text from the server or the user,
  so nobody can inject HTML into the page.

  Uses drawRoute() and clearRoute() from map.js, and selectTab(), setFormVisible(),
  setFormSummary(), scrollToResults() and collapseSnapshot() from layout.js.
*/

// Most bars in the step chart; longer trips join neighboring steps into one bar.
const MAX_STEP_BARS = 40;

const webexStatus = document.getElementById("webex-status");
const WEBEX_NEUTRAL_TEXT = webexStatus.textContent;

// payload is the form body that got these results; the Compare button sends it again.
function showResults(data, payload = null) {
  const s = data.summary;
  const summary = document.getElementById("summary");
  summary.replaceChildren();
  // Trips with stops (F6) read "From Manila via Makati to Pasig".
  const stops = Array.isArray(s.stops) ? s.stops : [];
  const via = stops.length > 0 ? ` via ${stops.join(", ")}` : "";
  addLine(summary, `From ${s.from}${via} to ${s.to}`);

  const distance = document.createElement("p");
  distance.className = "big-number";
  distance.textContent = `${s.distance} ${s.unit}`;
  const chips = document.createElement("div");
  chips.className = "chips";
  addChip(chips, `Time ${s.duration}`);
  if (s.arrival !== null) addChip(chips, `Arrive ${s.arrival}`);
  summary.append(distance, chips);

  showFuel(s);

  const warnings = document.getElementById("warnings");
  warnings.replaceChildren();
  const roadWarnings = Array.isArray(data.warnings) ? data.warnings : [];
  if (roadWarnings.length === 0) {
    addBadge(warnings, "No road warnings reported", "badge badge-ok segment");
  } else {
    roadWarnings.forEach((warning) => addBadge(warnings, warning, "badge segment"));
  }

  const stepList = Array.isArray(data.steps) ? data.steps : [];
  const steps = document.getElementById("steps");
  steps.replaceChildren();
  stepList.forEach((step) => {
    const row = steps.insertRow();
    row.insertCell().textContent = step.n;
    row.insertCell().textContent = step.narrative;
    row.insertCell().textContent = `${step.distance} ${s.unit}`;
  });

  showStepBars(stepList, s.unit);
  setStepsVisible(stepList.length > 0);
  selectTab("steps");

  drawRoute(data.map); // the interactive map; draws nothing if the reply has no map
  showMap(s.from, s.to, stops);
  showWebexStatus(data.webexSent);
  resetCompare(payload);
  document.getElementById("results").hidden = false;
  // Collapse the form to one line, so the summary and the insights fit on the screen.
  setFormSummary(s.from, s.to);
  setFormVisible(false);
  scrollToResults();
}

// Fuel use and cost, or a short note when the fuel fields were left blank.
function showFuel(s) {
  const insights = document.getElementById("insights");
  insights.replaceChildren();
  if (s.fuelLiters === null) {
    addLine(insights, "Fill in the fuel efficiency to see the fuel estimate.");
    insights.firstChild.className = "empty-note";
    return;
  }
  const stats = document.createElement("div");
  stats.className = "stats";
  addStat(stats, "Estimated fuel", `${Number(s.fuelLiters).toFixed(2)} L`);
  if (s.fuelCost !== null) {
    addStat(stats, "Estimated fuel cost", `₱${Number(s.fuelCost).toFixed(2)}`);
  }
  insights.appendChild(stats);
}

// Mini bar chart: one bar per step (or per group of steps), as tall as its distance.
function showStepBars(stepList, unit) {
  const chart = document.getElementById("step-bars");
  chart.replaceChildren();
  const groupSize = Math.ceil(stepList.length / MAX_STEP_BARS) || 1;
  const groups = [];
  for (let i = 0; i < stepList.length; i += groupSize) {
    const group = stepList.slice(i, i + groupSize);
    const first = group[0].n;
    const last = group[group.length - 1].n;
    groups.push({
      label: first === last ? `Step ${first}` : `Steps ${first}-${last}`,
      distance: group.reduce((sum, step) => sum + step.distance, 0),
    });
  }
  const longest = Math.max(0, ...groups.map((group) => group.distance));
  chart.hidden = longest === 0;
  if (longest === 0) return;
  groups.forEach((group) => {
    const bar = document.createElement("div");
    bar.className = "bar";
    bar.style.height = `${Math.max((group.distance / longest) * 100, 4)}%`; // 4: always visible
    bar.title = `${group.label}: ${group.distance.toFixed(2)} ${unit}`;
    chart.appendChild(bar);
  });
}

// The steps table, or the "Get directions" note when there are no steps.
function setStepsVisible(visible) {
  document.querySelector("#panel-steps .table-wrap").hidden = !visible;
  document.getElementById("steps-empty").hidden = visible;
}

// webexSent (F9, TKT-504) says whether the trip summary reached the Webex room: true shows
// the green badge, false "Not sent". Without it (no trip yet, or an error) the line is neutral.
function showWebexStatus(webexSent) {
  if (webexSent !== true) {
    webexStatus.textContent = webexSent === false ? "Not sent" : WEBEX_NEUTRAL_TEXT;
    return;
  }
  const badge = document.createElement("span");
  badge.id = "webex-badge";
  badge.className = "badge badge-ok";
  badge.textContent = "Sent to Webex";
  webexStatus.replaceChildren(badge);
}

// Route map (F7, owner: Justine).
// The image comes from our own server (GET /api/map), which asks MapQuest for it,
// so the API key never reaches the browser. The route type and avoid options are
// sent too, and the stops (F6) in order, so the map shows the same route as the directions.
// The map stays hidden until the image has loaded, and stays hidden if it fails:
// the directions still work without it.
function showMap(orig, dest, stops = []) {
  const img = document.getElementById("route-map");
  const params = new URLSearchParams({ orig, dest });
  stops.forEach((stop) => params.append("stops", stop));
  params.append("routeType", document.getElementById("route-type").value);
  ["avoid-tolls", "avoid-highways"].forEach((id) => {
    const checkbox = document.getElementById(id);
    if (checkbox.checked) params.append("avoids", checkbox.value);
  });

  setSnapshotVisible(false);
  img.onload = () => setSnapshotVisible(true);
  img.onerror = () => setSnapshotVisible(false);
  img.alt = `Map of the route from ${orig} to ${dest}`;
  img.src = `/api/map?${params}`;
}

function hideMap() {
  const img = document.getElementById("route-map");
  img.onload = null;
  img.onerror = null;
  img.removeAttribute("src");
  setSnapshotVisible(false);
}

// Show or hide the static map together with the card around it.
function setSnapshotVisible(visible) {
  document.getElementById("map-box").hidden = !visible;
  document.getElementById("snapshot-card").hidden = !visible;
  if (!visible) collapseSnapshot();
}

function showError(message) {
  const box = document.getElementById("error-box");
  box.textContent = message;
  box.hidden = false;
  document.getElementById("results").hidden = true;
  document.getElementById("steps").replaceChildren();
  setStepsVisible(false);
  hideMap();
  clearRoute();
  showWebexStatus();
  resetCompare(null); // the Compare tab is outside #results, so clear it too
  setFormVisible(true); // so the user can fix the locations
  box.scrollIntoView({ block: "nearest" }); // the form above it can be taller than the screen
}

function clearMessages() {
  document.getElementById("error-box").hidden = true;
}

function addLine(container, text) {
  const p = document.createElement("p");
  p.textContent = text;
  container.appendChild(p);
}

function addChip(container, text) {
  const chip = document.createElement("span");
  chip.className = "chip";
  chip.textContent = text;
  container.appendChild(chip);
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

// A new trip is on screen (or none, after an error): hide the old comparison and remember the trip.
function resetCompare(payload) {
  compareTrip = payload;
  // The comparison only covers driving routes, so walking and bicycle trips get a note, not the button.
  const canCompare = payload !== null && !["pedestrian", "bicycle"].includes(payload.routeType);
  compareBtn.hidden = !canCompare;
  document.getElementById("compare-empty").hidden = canCompare;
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
  // The button is in the Compare tab, so the error box can be off screen.
  box.scrollIntoView({ block: "center" });
}

function setCompareLoading(isLoading) {
  compareBtn.disabled = isLoading;
  compareBtn.textContent = isLoading ? "Comparing..." : COMPARE_TEXT;
  compareBtn.classList.toggle("loading", isLoading);
}
