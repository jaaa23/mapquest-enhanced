const form = document.getElementById("route-form");
const submitBtn = document.getElementById("submit-btn");
const BUTTON_TEXT = submitBtn.textContent;
const LOADING_TEXT = "Getting directions...";

const AVOID_IDS = ["avoid-tolls", "avoid-highways"];

const MAX_STOPS = 3;
const stopsList = document.getElementById("stops-list");
const addStopBtn = document.getElementById("add-stop-btn");

addStopBtn.addEventListener("click", () => {
  const input = addStop();
  if (input) input.focus();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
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
      showResults(data, payload);
      loadHistory();
    } else {
      showError(data.message || "Something went wrong. Please try again.");
    }
  } catch (err) {
    showError(err.message);
  } finally {
    setLoading(false);
  }
});

form.addEventListener("input", (event) => {
  event.target.classList.remove("input-error");
  event.target.removeAttribute("aria-invalid");
});


function readForm() {
  return {
    orig: field("orig").value.trim(),
    dest: field("dest").value.trim(),
    stops: stopInputs()
      .map((input) => input.value.trim())
      .filter((stop) => stop !== ""),
    unit: field("unit").value,
    routeType: field("route-type").value,
    avoids: AVOID_IDS
      .map((id) => field(id))
      .filter((box) => box.checked)
      .map((box) => box.value),
    kmPerLiter: field("km-per-liter").value.trim(),
    fuelPrice: field("fuel-price").value.trim(),
  };
}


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

  if (payload.stops.length === 0 && sameLocation(payload.orig, payload.dest)) {
    return {
      message: "The starting location and the destination are the same. Please change one of them.",
      fields: [field("dest")],
    };
  }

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

function sameLocation(a, b) {
  const normalize = (text) => text.toLowerCase().replace(/\s+/g, " ").trim();
  return normalize(a) === normalize(b);
}

function isBlankOrPositive(input) {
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
    return await response.json();
  } catch (err) {
    throw new Error(`The server had a problem (HTTP ${response.status}). Please try again.`);
  }
}


function setLoading(isLoading) {
  submitBtn.disabled = isLoading;
  submitBtn.textContent = isLoading ? LOADING_TEXT : BUTTON_TEXT;
  submitBtn.classList.toggle("loading", isLoading);
  form.setAttribute("aria-busy", String(isLoading));
}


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

function clearStops() {
  stopsList.replaceChildren();
  updateStops();
}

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


function planAgain(trip) {
  if (submitBtn.disabled) return;
  clearStops();
  field("orig").value = trip.from || "";
  field("dest").value = trip.to || "";
  document.querySelector(".results-column").scrollIntoView({ behavior: "smooth", block: "start" });
  form.requestSubmit();
}

function field(id) {
  return document.getElementById(id);
}
