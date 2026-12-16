/*
  map.js - The interactive Leaflet map behind the panels (TKT-523).

  results.js calls drawRoute() with the "map" part of the server's reply
  ("API contract" in README.md), and clearRoute() after an error.

  Leaflet comes from a CDN. If it can't load, window.L is missing: routeMap stays
  null, every function that uses L returns early, and the page shows the static
  route snapshot instead (the "no-leaflet" class on <body>). Any new function that
  uses L or routeMap needs the same check.
*/

const OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const START_VIEW = { center: [12.5, 122.5], zoom: 6 }; // the Philippines
const ROUTE_COLOR = "#2b2e33";

const basemapButtons = {
  light: document.getElementById("basemap-light"),
  streets: document.getElementById("basemap-streets"),
};
const fitRouteBtn = document.getElementById("fit-route-btn");

let tileLayer = null;
let routeLayer = null; // the line and the pins of the current route
const routeMap = createMap();

// Return the Leaflet map, or null if Leaflet did not load.
function createMap() {
  if (!window.L) {
    document.body.classList.add("no-leaflet");
    return null;
  }
  const animate = !prefersReducedMotion();
  const map = L.map("map", {
    zoomControl: false,
    attributionControl: false,
    zoomAnimation: animate,
    fadeAnimation: animate,
    markerZoomAnimation: animate,
  }).setView(START_VIEW.center, START_VIEW.zoom);
  // style.css centers the bottomleft corner, so no panel covers the attribution.
  L.control.attribution({ position: "bottomleft" }).addTo(map);
  // Leaflet's corners sit behind the panels, so the zoom buttons move into the right
  // column, above the route snapshot.
  const zoom = L.control.zoom().addTo(map);
  document.getElementById("zoom-slot").appendChild(zoom.getContainer());
  // "Light" and "Streets" are the same tiles: style.css softens .tiles-light only,
  // so the route, the pins and the attribution keep their colors.
  tileLayer = L.tileLayer(OSM_TILES, {
    maxZoom: 19,
    attribution: OSM_ATTRIBUTION,
    className: "tiles-light",
  }).addTo(map);
  return map;
}

function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// Show "light" (softened) or "streets" (plain OpenStreetMap).
function setBasemap(name) {
  if (!routeMap) return;
  tileLayer.getContainer().classList.toggle("tiles-light", name === "light");
  Object.entries(basemapButtons).forEach(([key, button]) => {
    button.setAttribute("aria-pressed", String(key === name));
  });
}

// Draw the route line and its pins, then fit them in view.
// data is the reply's "map" field. If it is missing or empty, nothing is drawn.
function drawRoute(data) {
  clearRoute();
  if (!routeMap) return;

  const shape = data && Array.isArray(data.shape) ? data.shape : [];
  const points = data && Array.isArray(data.points) ? data.points : [];
  if (shape.length === 0 && points.length === 0) return;

  routeLayer = L.featureGroup().addTo(routeMap);
  if (shape.length > 0) {
    // A wide white line under the charcoal one makes the casing.
    L.polyline(shape, { color: "#ffffff", weight: 9, opacity: 0.95, interactive: false }).addTo(routeLayer);
    L.polyline(shape, { color: ROUTE_COLOR, weight: 4, interactive: false }).addTo(routeLayer);
  }
  points.forEach(addPin);

  fitRouteBtn.disabled = false;
  fitRoute();
}

// A pin with its label always showing ("Start", "Stop 1", "Destination").
// The tooltip adds the place name on hover or keyboard focus.
function addPin(point) {
  if (!routeMap) return;
  const text = `${point.label}: ${point.name}`;
  const kind = { Start: "pin-start", Destination: "pin-destination" }[point.label] || "pin-stop";
  const tag = document.createElement("span");
  tag.className = "pin-label";
  tag.textContent = point.label;
  const icon = L.divIcon({ className: `map-pin ${kind}`, html: tag, iconSize: [18, 18] });
  const marker = L.marker([point.lat, point.lng], { icon }).addTo(routeLayer);
  // Leaflet reads a text tooltip as HTML. The name was typed by a user, so pass
  // an element filled with textContent instead.
  const label = document.createElement("span");
  label.textContent = text;
  marker.bindTooltip(label, { direction: "top", offset: [0, -12] });
  marker.getElement().setAttribute("aria-label", text);
}

function clearRoute() {
  fitRouteBtn.disabled = true;
  if (!routeMap || !routeLayer) return;
  routeLayer.remove();
  routeLayer = null;
}

// Zoom so the whole route shows in the part of the map that the panels don't cover.
function fitRoute() {
  if (!routeMap || !routeLayer) return;
  let left = 0;
  let right = 0;
  if (isWideScreen() && !panelsHidden()) {
    left = document.getElementById("left-panel").getBoundingClientRect().right;
    right = window.innerWidth - document.getElementById("right-panel").getBoundingClientRect().left;
  }
  routeMap.fitBounds(routeLayer.getBounds(), {
    paddingTopLeft: [left + 48, 60], // room for the pin labels
    paddingBottomRight: [right + 48, 110], // 110: the labels, above the toolbar
    maxZoom: 16,
    animate: !prefersReducedMotion(),
  });
}

basemapButtons.light.addEventListener("click", () => setBasemap("light"));
basemapButtons.streets.addEventListener("click", () => setBasemap("streets"));
fitRouteBtn.addEventListener("click", fitRoute);
