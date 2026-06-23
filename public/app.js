const listElement = document.querySelector("#inspection-list");
const countElement = document.querySelector("#inspection-count");
const openCountElement = document.querySelector("#open-count");
const statusFilter = document.querySelector("#status-filter");
const template = document.querySelector("#inspection-card-template");

let inspections = [];

function formatDate(value) {
  return new Intl.DateTimeFormat("en", {
    day: "2-digit",
    month: "short",
    year: "numeric"
  }).format(new Date(`${value}T00:00:00`));
}

function renderInspection(inspection) {
  const card = template.content.firstElementChild.cloneNode(true);

  card.querySelector(".inspection-id").textContent = inspection.id;
  card.querySelector("h3").textContent = inspection.asset;
  card.querySelector(".location").textContent = inspection.location;
  card.querySelector(".owner").textContent = inspection.owner;
  card.querySelector(".due-date").textContent = formatDate(inspection.dueDate);

  const status = card.querySelector(".status");
  status.textContent = inspection.status;
  status.dataset.status = inspection.status;

  const checklist = card.querySelector(".checklist");
  inspection.checklist.forEach((item) => {
    const listItem = document.createElement("li");
    listItem.textContent = item;
    checklist.append(listItem);
  });

  return card;
}

function renderInspections() {
  const selectedStatus = statusFilter.value;
  const visibleInspections =
    selectedStatus === "all"
      ? inspections
      : inspections.filter((inspection) => inspection.status === selectedStatus);

  listElement.replaceChildren();

  if (visibleInspections.length === 0) {
    const emptyState = document.createElement("p");
    emptyState.className = "empty-state";
    emptyState.textContent = "No inspections match the selected filter.";
    listElement.append(emptyState);
  } else {
    listElement.append(...visibleInspections.map(renderInspection));
  }

  countElement.textContent = `${visibleInspections.length} inspection${
    visibleInspections.length === 1 ? "" : "s"
  } shown`;
}

async function loadInspections() {
  try {
    const response = await fetch("/api/inspections");

    if (!response.ok) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const payload = await response.json();
    inspections = payload.inspections;

    openCountElement.textContent = inspections.filter(
      (inspection) => inspection.status !== "Completed"
    ).length;
    renderInspections();
  } catch (error) {
    console.error(error);
    openCountElement.textContent = "-";
    countElement.textContent = "Unable to load inspections";
    listElement.innerHTML =
      '<p class="error-state">The sample data could not be loaded. Please restart the app and try again.</p>';
  }
}

statusFilter.addEventListener("change", renderInspections);

await loadInspections();
