const progressFills = document.querySelectorAll(".progress-fill");
const taskSort = document.getElementById("taskSort");
const taskList = document.getElementById("taskList");
const invoiceFilter = document.getElementById("invoiceFilter");
const invoiceClientSearch = document.getElementById("invoiceClientSearch");
const draftButtons = document.querySelectorAll(".draft-btn");
const draftOutput = document.getElementById("draftOutput");
const draftsJson = document.getElementById("followupDrafts");

progressFills.forEach((bar) => {
  const value = Number(bar.dataset.progress || 0);
  bar.style.width = `${value}%`;
});

function priorityScore(value) {
  if (value === "high") return 3;
  if (value === "medium") return 2;
  return 1;
}

function sortTasks(mode) {
  if (!taskList) return;
  const items = Array.from(taskList.querySelectorAll("li"));
  const direction = mode === "low_to_high" ? 1 : -1;

  items.sort((a, b) => {
    const aScore = priorityScore(a.dataset.priority || "low");
    const bScore = priorityScore(b.dataset.priority || "low");
    return (aScore - bScore) * direction;
  });

  items.forEach((item) => taskList.appendChild(item));
}

if (taskSort) {
  taskSort.addEventListener("change", (event) => {
    sortTasks(event.target.value);
  });
  sortTasks(taskSort.value);
}

function applyInvoiceFilters() {
  const selectedStatus = invoiceFilter ? invoiceFilter.value : "all";
  const searchTerm = invoiceClientSearch ? invoiceClientSearch.value.trim().toLowerCase() : "";
  const invoiceItems = document.querySelectorAll("[data-invoice-status]");

  invoiceItems.forEach((item) => {
    const status = item.dataset.invoiceStatus || "";
    const client = item.dataset.invoiceClient || "";
    const statusMatch = selectedStatus === "all" || status === selectedStatus;
    const clientMatch = !searchTerm || client.includes(searchTerm);
    item.style.display = statusMatch && clientMatch ? "grid" : "none";
  });
}

if (invoiceFilter) {
  invoiceFilter.addEventListener("change", applyInvoiceFilters);
}

if (invoiceClientSearch) {
  invoiceClientSearch.addEventListener("input", applyInvoiceFilters);
}
applyInvoiceFilters();

let followupDrafts = [];
if (draftsJson) {
  try {
    followupDrafts = JSON.parse(draftsJson.textContent);
  } catch (error) {
    followupDrafts = [];
  }
}

draftButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const draftIndex = Number(button.dataset.draftIndex);
    const selected = followupDrafts[draftIndex];
    if (!selected || !draftOutput) return;

    draftOutput.value = selected.draft
      .replace("{client}", "[Client Name]")
      .replace("{invoice_id}", "[Invoice ID]")
      .replace("{project}", "[Project Name]")
      .replace("{progress}", "[Progress]");
  });
});

const assistantMessage = document.getElementById("assistantMessage");
const assistantSend = document.getElementById("assistantSend");
const assistantOutput = document.getElementById("assistantOutput");
const chipButtons = document.querySelectorAll(".chip-btn");

async function callAssistant(payload) {
  if (!assistantOutput) return;
  assistantOutput.textContent = "Thinking...";
  try {
    const response = await fetch("/api/assistant", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Assistant request failed.");
    }
    assistantOutput.textContent = data.answer || "";
  } catch (err) {
    assistantOutput.textContent = err.message;
  }
}

if (assistantSend && assistantMessage) {
  assistantSend.addEventListener("click", () => {
    const text = assistantMessage.value.trim();
    if (!text) return;
    callAssistant({ message: text });
  });

  assistantMessage.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      assistantSend.click();
    }
  });
}

chipButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    const promptId = btn.dataset.promptId;
    if (promptId) {
      callAssistant({ prompt_id: promptId });
    }
  });
});

const agencySelect = document.getElementById("agencySelect");
if (agencySelect) {
  agencySelect.addEventListener("change", async () => {
    const agencyId = agencySelect.value;
    try {
      const response = await fetch("/api/agency", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agency_id: agencyId }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.error || "Could not switch profile.");
      }
      window.location.reload();
    } catch (err) {
      window.alert(err.message);
    }
  });
}
