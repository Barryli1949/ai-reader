const form = document.querySelector("#job-form");
const statusPanel = document.querySelector("#status-panel");
const bar = document.querySelector("#bar");
const statusText = document.querySelector("#status-text");
const warningsEl = document.querySelector("#warnings");
const result = document.querySelector("#result");
const readerLink = document.querySelector("#reader-link");
const resultDir = document.querySelector("#result-dir");
const submitButton = form.querySelector("button");

const currentJobKey = "booklab.currentJobId";
const formDraftKey = "booklab.formDraft";
let timer = null;

function isActive(job) {
  return ["queued", "running", "needs_ranges"].includes(job.state);
}

function stopPolling() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  }
}

function rememberJob(job) {
  if (job?.id) {
    localStorage.setItem(currentJobKey, job.id);
  }
}

function clearRememberedJob() {
  localStorage.removeItem(currentJobKey);
}

function saveFormDraft() {
  const draft = {};
  for (const element of form.elements) {
    if (!element.name || element.type === "file" || element.type === "submit") {
      continue;
    }
    draft[element.name] = element.type === "checkbox" ? element.checked : element.value;
  }
  localStorage.setItem(formDraftKey, JSON.stringify(draft));
}

function restoreFormDraft() {
  const raw = localStorage.getItem(formDraftKey);
  if (!raw) return;
  try {
    const draft = JSON.parse(raw);
    for (const element of form.elements) {
      if (!element.name || !(element.name in draft) || element.type === "file") {
        continue;
      }
      if (element.type === "checkbox") {
        element.checked = Boolean(draft[element.name]);
      } else {
        element.value = draft[element.name] || "";
      }
    }
  } catch (error) {
    localStorage.removeItem(formDraftKey);
  }
}

function setStatus(job) {
  rememberJob(job);
  statusPanel.hidden = false;
  bar.style.width = `${job.progress || 0}%`;
  statusText.textContent = `${job.state} · ${job.message || ""}`;
  warningsEl.innerHTML = "";
  (job.warnings || []).forEach((warning) => {
    const li = document.createElement("li");
    li.textContent = warning;
    warningsEl.appendChild(li);
  });

  submitButton.disabled = isActive(job);
  result.hidden = job.state !== "done";

  if (job.state === "done") {
    stopPolling();
    readerLink.href = job.reader_url || "#";
    resultDir.textContent = `输出目录：${job.result_dir || ""}`;
  }

  if (job.state === "error") {
    stopPolling();
    statusText.textContent = `error · ${job.error || "处理失败"}`;
    submitButton.disabled = false;
  }
}

async function loadJob(jobId) {
  const response = await fetch(`/api/jobs/${jobId}`);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

async function poll(jobId) {
  setStatus(await loadJob(jobId));
}

function startPolling(jobId) {
  stopPolling();
  timer = setInterval(() => poll(jobId).catch((error) => {
    statusText.textContent = error.message;
  }), 1500);
}

async function restoreJob() {
  const jobId = localStorage.getItem(currentJobKey);
  if (!jobId) return;
  try {
    const job = await loadJob(jobId);
    setStatus(job);
    if (isActive(job)) {
      startPolling(job.id);
    }
  } catch (error) {
    clearRememberedJob();
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  saveFormDraft();
  stopPolling();
  result.hidden = true;
  statusPanel.hidden = false;
  warningsEl.innerHTML = "";
  submitButton.disabled = true;
  statusText.textContent = "提交中...";
  bar.style.width = "3%";

  const data = new FormData(form);
  try {
    const response = await fetch("/api/jobs", { method: "POST", body: data });
    if (!response.ok) throw new Error(await response.text());
    const job = await response.json();
    setStatus(job);
    if (isActive(job)) {
      startPolling(job.id);
    }
  } catch (error) {
    statusText.textContent = error.message;
    submitButton.disabled = false;
  }
});

form.addEventListener("input", saveFormDraft);
form.addEventListener("change", saveFormDraft);

restoreFormDraft();
restoreJob();
