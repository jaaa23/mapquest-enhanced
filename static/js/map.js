const OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const START_VIEW = { center: [12.5, 122.5], zoom: 6 };
const ROUTE_COLOR = "#2b2e33";

const basemapButtons = {
  light: document.getElementById("basemap-light"),
  streets: document.getElementById("basemap-streets"),
};
const fitRouteBtn = document.getElementById("fit-route-btn");

let tileLayer = null;
let routeLayer = null;
const routeMap = createMap();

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
  L.control.attribution({ position: "bottomleft" }).addTo(map);
  const zoom = L.control.zoom().addTo(map);
  document.getElementById("zoom-slot").appendChild(zoom.getContainer());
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

function setBasemap(name) {
  if (!routeMap) return;
  tileLayer.getContainer().classList.toggle("tiles-light", name === "light");
  Object.entries(basemapButtons).forEach(([key, button]) => {
    button.setAttribute("aria-pressed", String(key === name));
  });
}

function drawRoute(data) {
  clearRoute();
  if (!routeMap) return;

  const shape = data && Array.isArray(data.shape) ? data.shape : [];
  const points = data && Array.isArray(data.points) ? data.points : [];
  if (shape.length === 0 && points.length === 0) return;

  routeLayer = L.featureGroup().addTo(routeMap);
  if (shape.length > 0) {
    L.polyline(shape, { color: "#ffffff", weight: 9, opacity: 0.95, interactive: false }).addTo(routeLayer);
    L.polyline(shape, { color: ROUTE_COLOR, weight: 4, interactive: false }).addTo(routeLayer);
  }
  points.forEach(addPin);

  fitRouteBtn.disabled = false;
  fitRoute();
}

function addPin(point) {
  if (!routeMap) return;
  const text = `${point.label}: ${point.name}`;
  const kind = { Start: "pin-start", Destination: "pin-destination" }[point.label] || "pin-stop";
  const tag = document.createElement("span");
  tag.className = "pin-label";
  tag.textContent = point.label;
  const icon = L.divIcon({ className: `map-pin ${kind}`, html: tag, iconSize: [18, 18] });
  const marker = L.marker([point.lat, point.lng], { icon }).addTo(routeLayer);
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

function fitRoute() {
  if (!routeMap || !routeLayer) return;
  let left = 0;
  let right = 0;
  if (isWideScreen() && !panelsHidden()) {
    left = document.getElementById("left-panel").getBoundingClientRect().right;
    right = window.innerWidth - document.getElementById("right-panel").getBoundingClientRect().left;
  }
  routeMap.fitBounds(routeLayer.getBounds(), {
    paddingTopLeft: [left + 48, 60],
    paddingBottomRight: [right + 48, 110],
    maxZoom: 16,
    animate: !prefersReducedMotion(),
  });
}

basemapButtons.light.addEventListener("click", () => setBasemap("light"));
basemapButtons.streets.addEventListener("click", () => setBasemap("streets"));
fitRouteBtn.addEventListener("click", fitRoute);
