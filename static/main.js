let polling = null;

function startScrape() {
  const input = document.getElementById("urlInput");
  let url = input.value.trim();

  if (!url) {
    showError("Please enter a URL to scrape.");
    return;
  }

  if (!url.startsWith("http://") && !url.startsWith("https://")) {
    url = "https://" + url;
  }

  setLoading(true);
  showProgress();
  hideError();
  clearProgressLog();

  fetch("/scrape", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  })
    .then((r) => r.json())
    .then((data) => {
      if (data.error) {
        showError(data.error);
        setLoading(false);
        hideProgress();
        return;
      }
      pollStatus();
    })
    .catch((err) => {
      showError("Failed to connect to server: " + err.message);
      setLoading(false);
      hideProgress();
    });
}

function pollStatus() {
  if (polling) clearInterval(polling);
  polling = setInterval(async () => {
    try {
      const res = await fetch("/status");
      const data = await res.json();

      updateProgressLog(data.progress || []);

      if (data.done) {
        clearInterval(polling);
        setLoading(false);
        document.getElementById("progressBar").classList.add("done");
        document.getElementById("progressLabel").textContent = "Complete!";

        if (data.error) {
          showError(data.error);
          hideProgress();
        } else {
          setTimeout(() => {
            hideProgress();
            refreshArticles();
          }, 1200);
        }
      }
    } catch (e) {
      clearInterval(polling);
      setLoading(false);
    }
  }, 800);
}

let lastLogCount = 0;

function updateProgressLog(lines) {
  const log = document.getElementById("progressLog");
  if (lines.length === lastLogCount) return;

  for (let i = lastLogCount; i < lines.length; i++) {
    const div = document.createElement("div");
    div.className = "log-line";
    const text = lines[i];
    if (text.includes("✅") || text.includes("💾")) div.classList.add("success");
    else if (text.includes("🤖") || text.includes("🔍")) div.classList.add("info");
    div.textContent = text;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }
  lastLogCount = lines.length;
}

function clearProgressLog() {
  document.getElementById("progressLog").innerHTML = "";
  lastLogCount = 0;
  document.getElementById("progressBar").classList.remove("done");
  document.getElementById("progressLabel").textContent = "Processing...";
}

function refreshArticles() {
  fetch("/articles")
    .then((r) => r.json())
    .then((articles) => {
      const grid = document.getElementById("articlesGrid");
      const empty = document.getElementById("emptyState");
      const count = document.getElementById("articleCount");

      if (empty) empty.remove();
      count.textContent = `${articles.length} articles`;

      grid.innerHTML = "";
      articles.forEach((article, i) => {
        const card = document.createElement("article");
        card.className = "article-card";
        card.style.setProperty("--delay", `${i * 0.07}s`);
        card.innerHTML = `
          <div class="card-top">
            <span class="card-date mono">${article.published_date || "Unknown date"}</span>
            <div class="card-tag">AI Summary</div>
          </div>
          <h3 class="card-title">${escapeHtml(article.title || "Untitled Article")}</h3>
          <p class="card-summary">${escapeHtml(article.summary || "No summary available.")}</p>
          <div class="card-footer">
            <a href="${escapeHtml(article.url)}" target="_blank" class="read-more">
              Read full article <span>↗</span>
            </a>
          </div>
        `;
        grid.appendChild(card);
      });
    })
    .catch((e) => console.error("Failed to refresh articles", e));
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.appendChild(document.createTextNode(str));
  return div.innerHTML;
}

function setLoading(loading) {
  const btn = document.getElementById("scrapeBtn");
  btn.disabled = loading;
  btn.querySelector(".btn-text").textContent = loading ? "Scraping..." : "Scrape";
}

function showProgress() {
  document.getElementById("progressBox").classList.remove("hidden");
}

function hideProgress() {
  document.getElementById("progressBox").classList.add("hidden");
}

function showError(msg) {
  const box = document.getElementById("errorBox");
  box.textContent = "⚠ " + msg;
  box.classList.remove("hidden");
}

function hideError() {
  document.getElementById("errorBox").classList.add("hidden");
}

// Allow Enter key to submit
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("urlInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") startScrape();
  });
});