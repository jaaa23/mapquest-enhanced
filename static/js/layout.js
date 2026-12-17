const TAB_NAMES = ["steps", "history", "compare"];
const toggleFormBtn = document.getElementById("toggle-form-btn");
const togglePanelsBtn = document.getElementById("toggle-panels-btn");
const snapshotCard = document.getElementById("snapshot-card");
const snapshotBtn = document.getElementById("snapshot-expand-btn");

function isWideScreen() {
  return window.matchMedia("(min-width: 900px)").matches;
}


function selectTab(name) {
  TAB_NAMES.forEach((tabName) => {
    const tab = document.getElementById(`tab-${tabName}`);
    const selected = tabName === name;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    document.getElementById(`panel-${tabName}`).hidden = !selected;
  });
}

TAB_NAMES.forEach((name, i) => {
  const tab = document.getElementById(`tab-${name}`);
  tab.addEventListener("click", () => selectTab(name));
  tab.addEventListener("keydown", (event) => {
    const last = TAB_NAMES.length - 1;
    const target = {
      ArrowRight: i === last ? 0 : i + 1,
      ArrowLeft: i === 0 ? last : i - 1,
      Home: 0,
      End: last,
    }[event.key];
    if (target === undefined) return;
    event.preventDefault();
    selectTab(TAB_NAMES[target]);
    document.getElementById(`tab-${TAB_NAMES[target]}`).focus();
  });
});


function setFormVisible(visible) {
  document.getElementById("route-form").hidden = !visible;
  document.getElementById("form-summary").hidden = visible;
  toggleFormBtn.setAttribute("aria-expanded", String(visible));
}

function setFormSummary(from, to) {
  const box = document.querySelector("#form-summary .form-summary-text");
  box.replaceChildren(...[from, "→", to].map((text) => {
    const part = document.createElement("span");
    part.textContent = text;
    return part;
  }));
  box.children[1].style.flex = "none";
  box.title = `${from} → ${to}`;
}

function scrollToResults() {
  document.getElementById("left-panel").scrollTop = 0;
  if (!isWideScreen()) window.scrollTo(0, 0);
}

function panelsHidden() {
  return document.body.classList.contains("panels-hidden");
}

function setPanelsHidden(hidden) {
  document.body.classList.toggle("panels-hidden", hidden);
  togglePanelsBtn.setAttribute("aria-pressed", String(hidden));
}

toggleFormBtn.addEventListener("click", () => {
  const show = panelsHidden() || document.getElementById("route-form").hidden;
  setPanelsHidden(false);
  setFormVisible(show);
});

togglePanelsBtn.addEventListener("click", () => setPanelsHidden(!panelsHidden()));

document.getElementById("edit-route-btn").addEventListener("click", () => {
  setFormVisible(true);
  document.getElementById("orig").focus();
});


document.getElementById("new-route-btn").addEventListener("click", () => {
  if (submitBtn.disabled) return;
  form.reset();
  clearStops();
  clearFieldErrors();
  clearMessages();
  setFormVisible(true);
  document.getElementById("orig").focus();
});


function setSnapshotExpanded(expanded) {
  snapshotCard.classList.toggle("expanded", expanded);
  snapshotBtn.setAttribute("aria-expanded", String(expanded));
}

function collapseSnapshot() {
  setSnapshotExpanded(false);
}

snapshotBtn.addEventListener("click", () => {
  setSnapshotExpanded(!snapshotCard.classList.contains("expanded"));
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") collapseSnapshot();
});
