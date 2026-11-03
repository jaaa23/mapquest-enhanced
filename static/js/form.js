/*
  form.js - Reads the form, checks it, and asks the server for directions.
  Owner: Miguel (F1 - form, input checks and history)

  Uses showResults(), showError() and clearMessages() from results.js,
  and loadHistory() from history.js.
*/

const form = document.getElementById("route-form");

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // stop the browser from reloading the page
  clearMessages();

  const payload = {
    orig: document.getElementById("orig").value.trim(),
    dest: document.getElementById("dest").value.trim(),
    unit: document.getElementById("unit").value,
    routeType: document.getElementById("route-type").value,
    avoids: [], // TODO (F1, Miguel): add the values of the ticked avoid checkboxes
    kmPerLiter: document.getElementById("km-per-liter").value,
    fuelPrice: document.getElementById("fuel-price").value,
  };

  // TODO (F1, Miguel): better checks before calling the server, e.g.
  //   - highlight the empty field in red and focus it
  //   - km per liter and fuel price must be positive numbers if filled in
  //   - start and destination must not be the same
  if (!payload.orig || !payload.dest) {
    showError("Please enter both a starting location and a destination.");
    return;
  }

  // TODO (F1, Miguel): disable the button and show "Loading..." while waiting.
  try {
    const response = await fetch("/api/directions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();

    if (data.ok) {
      showResults(data);
      loadHistory();
    } else {
      showError(data.message);
    }
  } catch (err) {
    showError("Could not reach the server. Is app.py still running?");
  }
});
