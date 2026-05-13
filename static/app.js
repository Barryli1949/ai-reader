const form = document.querySelector("#job-form");
const statusPanel = document.querySelector("#status-panel");
const bar = document.querySelector("#bar");
const statusText = document.querySelector("#status-text");
const warningsEl = document.querySelector("#warnings");
const result = document.querySelector("#result");
const readerLink = document.querySelector("#reader-link");
const resultDir = document.querySelector("#result-dir");

let timer = null;

function setStatus(job) {
  bar.style.width = `${job.progress || 0}%`;
  statusText.textContent = `${job.state} · ${job.message || ""}`;
  warningsEl.innerHTML = "";
  (job.warnings || []).forEach((warning) => {
    const li = document.createElement("li");
    li.textContent = warning;
    warningsEl.appendChild(li);
  });
  if (job.state === "done") {
    clearInterval(timer);
    result.hidden = false;
    readerLink.href = job.reader_url;
    resultDir.textContent = `输出目录：${job.result_dir}`;
    form.querySelector("button").disabled = false;
  }
  if (job.state === "error") {
    clearInterval(timer);
    statusText.textContent = `error · ${job.error || "处理失败"}`;
    form.querySelector("button").disabled = false;
  }
}

async function poll(jobId) {
  const response = await fetch(`/api/jobs/${jobId}`);
  if (!response.ok) throw new Error(await response.text());
  setStatus(await response.json());
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  result.hidden = true;
  statusPanel.hidden = false;
  warningsEl.innerHTML = "";
  form.querySelector("button").disabled = true;
  statusText.textContent = "提交中...";
  bar.style.width = "3%";

  const data = new FormData(form);
  try {
    const response = await fetch("/api/jobs", { method: "POST", body: data });
    if (!response.ok) throw new Error(await response.text());
    const job = await response.json();
    setStatus(job);
    timer = setInterval(() => poll(job.id).catch((error) => {
      statusText.textContent = error.message;
    }), 1500);
  } catch (error) {
    statusText.textContent = error.message;
    form.querySelector("button").disabled = false;
  }
});

