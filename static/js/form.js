/*
  form.js - Reads the form, checks it, and asks the server for directions.
  Owner: Miguel (F1 - form, input checks and history)

  Uses showResults(), showError() and clearMessages() from results.js,
  and loadHistory() from history.js.

  Multiple stops (F6): "+ Add stop" adds up to MAX_STOPS boxes between the start
  and the destination, each with its own remove (x) button. Filled-in stops are
  sent in order as "stops"; blank ones are left out.

  Flow when the user clicks "Get directions":
    1. Read every field into one payload (the format is in README.md, "API contract").
    2. Check the input here first, so obvious mistakes never reach the server.
       A bad field gets the CSS class "input-error" and the cursor moves to it.
    3. Show the loading state, send the payload to POST /api/directions,
       then draw the reply (results.js) and refresh the recent trips (history.js).
*/

const form = document.getElementById("route-form");
const submitBtn = document.getElementById("submit-btn");
const BUTTON_TEXT = submitBtn.textContent;   // "Get directions"
const LOADING_TEXT = "Getting directions...";

// The avoid checkboxes. Their value="" attributes are the exact values app.py accepts.
const AVOID_IDS = ["avoid-tolls", "avoid-highways"];

// Stops between the start and the destination (F6). app.py allows the same maximum.
const MAX_STOPS = 3;
const stopsList = document.getElementById("stops-list");
const addStopBtn = document.getElementById("add-stop-btn");

addStopBtn.addEventListener("click", () => {
  const input = addStop();
  if (input) input.focus();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the browser from reloading the page
  clearMessages();
  clearFieldErrors();

  const payload = readForm();

  const problem = checkInput(payload);
  if (problem) {
    problem.fields.forEach(markFieldError);
    problem.fields[0].focus();
    showError(problem.message);
    return;
  }

  setLoading(true);
  try {
    const data = await requestDirections(payload);
    if (data.ok) {
      showResults(data, payload); // payload is kept for "Compare fastest vs shortest"
      loadHistory(); // the server saved this trip, so show it under "Recent trips"
    } else {
      showError(data.message || "Something went wrong. Please try again.");
    }
  } catch (err) {
    showError(err.message);
  } finally {
    setLoading(false); // always give the button back, even after an error
  }
});

// Remove a field's red highlight as soon as the user starts fixing it.
form.addEventListener("input", (event) => {
  event.target.classList.remove("input-error");
  event.target.removeAttribute("aria-invalid");
});

/* ---------- Reading the form ---------- */

// Collect every field into the JSON body that app.py expects.
function readForm() {
  return {
    orig: field("orig").value.trim(),
    dest: field("dest").value.trim(),
    stops: stopInputs()
      .map((input) => input.value.trim())
      .filter((stop) => stop !== ""), // blank stop boxes are ignored
    unit: field("unit").value,
    routeType: field("route-type").value,
    avoids: AVOID_IDS
      .map((id) => field(id))
      .filter((box) => box.checked)
      .map((box) => box.value), // e.g. ["Toll Road", "Limited Access"]
    kmPerLiter: field("km-per-liter").value.trim(),
    fuelPrice: field("fuel-price").value.trim(),
  };
}

/* ---------- Input checks ---------- */

// Return null if the input is fine, or {message, fields} for the first problem found.
// app.py checks again on the server; this just gives faster, clearer feedback.
function checkInput(payload) {
  const missing = [];
  if (!payload.orig) missing.push(field("orig"));
  if (!payload.dest) missing.push(field("dest"));
  if (missing.length === 2) {
    return { message: "Please enter both a starting location and a destination.", fields: missing };
  }
  if (missing.length === 1) {
    const which = missing[0].id === "orig" ? "a starting location" : "a destination";
    return { message: `Please enter ${which}.`, fields: missing };
  }

  if (payload.stops.length > MAX_STOPS) {
    return { message: `You can add up to ${MAX_STOPS} stops.`, fields: stopInputs() };
  }

  // Only a trip with no stops can't start and end in the same place (a round trip is fine).
  if (payload.stops.length === 0 && sameLocation(payload.orig, payload.dest)) {
    return {
      message: "The starting location and the destination are the same. Please change one of them.",
      fields: [field("dest")],
    };
  }

  // Fuel fields are optional, but if filled in they must be positive numbers.
  const badNumbers = [
    { id: "km-per-liter", label: "Fuel efficiency (km per liter)" },
    { id: "fuel-price", label: "Fuel price" },
  ].filter(({ id }) => !isBlankOrPositive(field(id)));
  if (badNumbers.length > 0) {
    const names = badNumbers.map((b) => b.label).join(" and ");
    const verb = badNumbers.length > 1
      ? "must be positive numbers, or leave them blank."
      : "must be a positive number, or leave it blank.";
    return {
      message: `${names} ${verb}`,
      fields: badNumbers.map((b) => field(b.id)),
    };
  }

  return null;
}

// "Manila" and "  manila " count as the same place.
function sameLocation(a, b) {
  const normalize = (text) => text.toLowerCase().replace(/\s+/g, " ").trim();
  return normalize(a) === normalize(b);
}

// True if a number input is empty, or holds a number greater than 0.
function isBlankOrPositive(input) {
  // Some browsers keep the value "" when the user types letters into a number box,
  // and flag it with validity.badInput instead.
  if (input.validity && input.validity.badInput) return false;
  const text = input.value.trim();
  if (text === "") return true;
  const number = Number(text);
  return Number.isFinite(number) && number > 0;
}

function markFieldError(input) {
  input.classList.add("input-error");
  input.setAttribute("aria-invalid", "true");
}

function clearFieldErrors() {
  form.querySelectorAll(".input-error").forEach((input) => {
    input.classList.remove("input-error");
    input.removeAttribute("aria-invalid");
  });
}

/* ---------- Talking to the server ---------- */

// Send the payload and return the parsed JSON reply.
// url is POST /api/directions, or POST /api/compare for the Compare button (results.js).
// Throws an Error with a friendly message if the server can't be reached
// or doesn't send back JSON (for example after a crash in app.py).
async function requestDirections(payload, url = "/api/directions") {
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch (err) {
    throw new Error("Could not reach the server. Is app.py still running?");
  }

  try {
    return await response.json(); // error replies (400/502) are JSON too
  } catch (err) {
    throw new Error(`The server had a problem (HTTP ${response.status}). Please try again.`);
  }
}

/* ---------- Loading state ---------- */

// While waiting: disable the button so the trip isn't sent twice, and change its text.
function setLoading(isLoading) {
  submitBtn.disabled = isLoading;
  submitBtn.textContent = isLoading ? LOADING_TEXT : BUTTON_TEXT;
  submitBtn.classList.toggle("loading", isLoading);
  form.setAttribute("aria-busy", String(isLoading));
}

/* ---------- Stops (F6) ---------- */

// Add one empty stop row before the destination. Returns its input, or null at the maximum.
function addStop() {
  if (stopInputs().length >= MAX_STOPS) return null;

  const row = document.createElement("div");
  row.className = "field stop-row-field";

  const label = document.createElement("label");
  const line = document.createElement("div");
  line.className = "stop-row";

  const input = document.createElement("input");
  input.type = "text";
  input.className = "stop-input";
  input.placeholder = "e.g. Makati";
  input.autocomplete = "off";

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "btn-remove-stop";
  remove.textContent = "×";
  remove.addEventListener("click", () => {
    row.remove();
    updateStops();
    addStopBtn.focus();
  });

  line.append(input, remove);
  row.append(label, line);
  stopsList.appendChild(row);
  updateStops();
  return input;
}

// Remove every stop (used when a past trip is planned again).
function clearStops() {
  stopsList.replaceChildren();
  updateStops();
}

// Renumber the stop labels and turn "Add stop" off at the maximum.
function updateStops() {
  stopsList.querySelectorAll(".stop-row-field").forEach((row, i) => {
    const id = `stop-${i + 1}`;
    const label = row.querySelector("label");
    label.textContent = `Stop ${i + 1}`;
    label.htmlFor = id;
    row.querySelector(".stop-input").id = id;
    row.querySelector(".btn-remove-stop").setAttribute("aria-label", `Remove stop ${i + 1}`);
  });
  const full = stopInputs().length >= MAX_STOPS;
  addStopBtn.disabled = full;
  addStopBtn.textContent = full ? `Up to ${MAX_STOPS} stops` : "+ Add stop";
}

function stopInputs() {
  return Array.from(stopsList.querySelectorAll(".stop-input"));
}

/* ---------- Used by history.js ---------- */

// Put a past trip back into the form and get its directions again.
// History only stores the two locations, so the other options stay as they are
// and any stops are removed.
function planAgain(trip) {
  if (submitBtn.disabled) return; // a request is already running
  clearStops();
  field("orig").value = trip.from || "";
  field("dest").value = trip.to || "";
  // Recent trips sit below the results, so bring the results back into view.
  document.querySelector(".results-column").scrollIntoView({ behavior: "smooth", block: "start" });
  form.requestSubmit();
}

// Small helper: get a form element by its id.
function field(id) {
  return document.getElementById(id);
}
