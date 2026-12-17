const MAX_STEP_BARS = 40;

const webexStatus = document.getElementById("webex-status");
const WEBEX_NEUTRAL_TEXT = webexStatus.textContent;

function showResults(data, payload = null) {
  const s = data.summary;
  const summary = document.getElementById("summary");
  summary.replaceChildren();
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

  drawRoute(data.map);
  showMap(s.from, s.to, stops);
  showWebexStatus(data.webexSent);
  resetCompare(payload);
  document.getElementById("results").hidden = false;
  setFormSummary(s.from, s.to);
  setFormVisible(false);
  scrollToResults();
}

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
    bar.style.height = `${Math.max((group.distance / longest) * 100, 4)}%`;
    bar.title = `${group.label}: ${group.distance.toFixed(2)} ${unit}`;
    chart.appendChild(bar);
  });
}

function setStepsVisible(visible) {
  document.querySelector("#panel-steps .table-wrap").hidden = !visible;
  document.getElementById("steps-empty").hidden = visible;
}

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
  resetCompare(null);
  setFormVisible(true);
  box.scrollIntoView({ block: "nearest" });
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

const compareBtn = document.getElementById("compare-btn");
const COMPARE_TEXT = compareBtn.textContent;
let compareTrip = null;

compareBtn.addEventListener("click", async () => {
  if (!compareTrip) return;
  const trip = compareTrip;
  clearMessages();
  setCompareLoading(true);
  try {
    const data = await requestDirections(trip, "/api/compare");
    if (trip !== compareTrip) return;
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

function resetCompare(payload) {
  compareTrip = payload;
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

function showCompareError(message) {
  const box = document.getElementById("error-box");
  box.textContent = message;
  box.hidden = false;
  document.getElementById("compare-table").hidden = true;
  box.scrollIntoView({ block: "center" });
}

function setCompareLoading(isLoading) {
  compareBtn.disabled = isLoading;
  compareBtn.textContent = isLoading ? "Comparing..." : COMPARE_TEXT;
  compareBtn.classList.toggle("loading", isLoading);
}
