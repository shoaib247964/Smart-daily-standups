const form = document.getElementById("standup-form");
const historyFeed = document.getElementById("history-feed");
const statusMessage = document.getElementById("status-message");
const submitButton = document.getElementById("submit-button");
const template = document.getElementById("history-item-template");

function setStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.style.color = isError ? "#c0392b" : "#5a6778";
}

function formatDate(value) {
  if (!value) return "Saved recently";
  return new Date(value).toLocaleString();
}

function createHistoryItem(item) {
  const fragment = template.content.cloneNode(true);
  fragment.querySelector(".history-date").textContent = formatDate(item.created_at);
  fragment.querySelector(".summary").textContent = item.summary;
  fragment.querySelector(".did").textContent = item.did;
  fragment.querySelector(".will-do").textContent = item.will_do;
  fragment.querySelector(".blockers").textContent = item.blockers;
  return fragment;
}

function renderHistory(items) {
  historyFeed.innerHTML = "";
  if (!items.length) {
    historyFeed.innerHTML = '<div class="empty-state">No standups saved yet.</div>';
    return;
  }

  items.forEach((item) => historyFeed.appendChild(createHistoryItem(item)));
}

async function readJson(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Request failed.");
  }
  return data;
}

async function loadHistory() {
  try {
    console.log("[UI] Loading standup history");
    const response = await fetch("/api/standups");
    const items = await readJson(response);
    renderHistory(items);
  } catch (error) {
    console.error("[UI] Failed to load history", error);
    historyFeed.innerHTML = `<div class="error-state">${error.message}</div>`;
  }
}

function getFormData() {
  return {
    did: form.did.value.trim(),
    will_do: form.will_do.value.trim(),
    blockers: form.blockers.value.trim(),
  };
}

async function submitStandup(event) {
  event.preventDefault();
  const payload = getFormData();
  console.log("[UI] Input received", payload);

  submitButton.disabled = true;
  setStatus("Formatting update and saving it...");

  try {
    const response = await fetch("/api/standups", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const savedItem = await readJson(response);
    console.log("[UI] Item saved", savedItem);
    form.reset();
    setStatus("Standup saved successfully.");
    await loadHistory();
  } catch (error) {
    console.error("[UI] Submit failed", error);
    setStatus(error.message, true);
  } finally {
    submitButton.disabled = false;
  }
}

form.addEventListener("submit", submitStandup);
loadHistory();
