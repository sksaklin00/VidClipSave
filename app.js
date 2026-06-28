const form = document.querySelector("#downloadForm");
const input = document.querySelector("#videoUrl");
const tabs = document.querySelectorAll(".platform-tab");
const optionCards = document.querySelectorAll(".option-card");
const resultBox = document.querySelector("#resultBox");
const resultTitle = document.querySelector("#resultTitle");
const resultMeta = document.querySelector("#resultMeta");
const statusPill = document.querySelector("#networkStatus");
const phoneScreen = document.querySelector("#phoneScreen");
const copyBtn = document.querySelector("#copyBtn");
const saveBtn = document.querySelector("#saveBtn");
const toast = document.querySelector("#toast");
const backendCard = document.querySelector("#backendCard");
const backendTitle = document.querySelector("#backendTitle");
const backendText = document.querySelector("#backendText");
const noticeBox = document.querySelector("#noticeBox");
const previewPlatform = document.querySelector("#previewPlatform");

const platformThemes = {
  youtube: "linear-gradient(145deg, #d82121, #f2b84b 52%, #17202a)",
  instagram: "linear-gradient(145deg, #d93672, #7d4fd3 48%, #f2b84b)",
  facebook: "linear-gradient(145deg, #2f6ddf, #0f8b8d 58%, #17202a)"
};

let selectedPlatform = "youtube";
let preparedLink = "";
let preparedDownloadUrl = "";

function apiPath(path) {
  return path;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("visible"), 2600);
}

function detectPlatform(value) {
  const url = value.toLowerCase();
  if (url.includes("instagram.com")) return "instagram";
  if (url.includes("facebook.com") || url.includes("fb.watch")) return "facebook";
  if (url.includes("youtube.com") || url.includes("youtu.be")) return "youtube";
  return selectedPlatform;
}

function setPlatform(platform) {
  selectedPlatform = platform;
  tabs.forEach((tab) => {
    const active = tab.dataset.platform === platform;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
  });
  phoneScreen.style.background = platformThemes[platform];
  previewPlatform.textContent = platform.charAt(0).toUpperCase() + platform.slice(1);
}

function selectedQuality() {
  return document.querySelector("input[name='quality']:checked").value;
}

function showNotice(message) {
  noticeBox.textContent = message;
  noticeBox.hidden = false;
}

function filenameFromDisposition(disposition) {
  if (!disposition) return "clipsave-download";
  const match = disposition.match(/filename="?([^"]+)"?/i);
  return match ? match[1] : "clipsave-download";
}

tabs.forEach((tab) => {
  tab.addEventListener("click", () => setPlatform(tab.dataset.platform));
});

optionCards.forEach((card) => {
  card.addEventListener("click", () => {
    optionCards.forEach((item) => item.classList.remove("selected"));
    card.classList.add("selected");
  });
});

input.addEventListener("input", () => {
  if (input.value.trim()) {
    setPlatform(detectPlatform(input.value));
  }
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const rawUrl = input.value.trim();

  if (!rawUrl) {
    showToast("Paste a video URL first.");
    return;
  }

  setPlatform(detectPlatform(rawUrl));
  statusPill.textContent = "Checking";
  resultBox.hidden = true;
  noticeBox.hidden = true;
  saveBtn.classList.add("disabled");

  prepareDownload(rawUrl, selectedQuality());
});

async function prepareDownload(rawUrl, quality) {
  try {
    const response = await fetch(apiPath("/api/prepare"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: rawUrl, quality })
    });
    const data = await response.json();

    if (!response.ok || !data.ok) {
      throw new Error(data.message || "Backend could not prepare this link.");
    }

    const platformName = selectedPlatform.charAt(0).toUpperCase() + selectedPlatform.slice(1);
    preparedLink = rawUrl;
    preparedDownloadUrl = data.downloadUrl;
    resultTitle.textContent = data.title || `${platformName} video`;
    resultMeta.textContent = `${quality} - ${data.message}`;
    resultBox.hidden = false;
    statusPill.textContent = "Ready";
    saveBtn.classList.toggle("disabled", Boolean(data.needsYtdlp));

    if (data.needsYtdlp) {
      showNotice("Platform download ke liye yt-dlp install karna padega. Direct MP4/WebM/MP3 links abhi download ho jayenge.");
      showToast("Backend connected, yt-dlp missing.");
    } else {
      showToast("Download ready.");
    }
  } catch (error) {
    statusPill.textContent = "Error";
    showNotice(error.message);
    showToast("Backend error.");
  }
}

copyBtn.addEventListener("click", async () => {
  if (!preparedLink) return;
  try {
    await navigator.clipboard.writeText(preparedLink);
    showToast("Link copied.");
  } catch {
    showToast("Copy is blocked by this browser.");
  }
});

saveBtn.addEventListener("click", async () => {
  if (!preparedDownloadUrl || saveBtn.classList.contains("disabled")) {
    showToast("Download engine is not ready for this link.");
    return;
  }

  statusPill.textContent = "Downloading";
  noticeBox.hidden = true;
  saveBtn.classList.add("disabled");

  try {
    const response = await fetch(apiPath(preparedDownloadUrl));
    const contentType = response.headers.get("Content-Type") || "";

    if (!response.ok || contentType.includes("application/json")) {
      let message = "Download failed.";
      try {
        const errorData = await response.json();
        message = errorData.message || message;
        if (errorData.detail) message += ` ${errorData.detail}`;
      } catch {
        message = await response.text();
      }
      throw new Error(message);
    }

    const blob = await response.blob();
    const filename = filenameFromDisposition(response.headers.get("Content-Disposition"));
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(objectUrl);
    statusPill.textContent = "Ready";
    showToast("Download started.");
  } catch (error) {
    statusPill.textContent = "Error";
    showNotice(error.message || "Download failed. Try another public link.");
    showToast("Download failed.");
  } finally {
    saveBtn.classList.remove("disabled");
  }
});

setPlatform(selectedPlatform);

async function checkBackend() {
  try {
    const response = await fetch(apiPath("/api/status"));
    const data = await response.json();
    if (!response.ok || !data.ok) throw new Error("Backend offline");

    backendCard.classList.toggle("warning", !data.ytdlp);
    backendCard.classList.remove("error");
    backendTitle.textContent = "Backend connected";
    backendText.textContent = data.ytdlp
      ? "Platform extractor available. Direct and supported platform links can run."
      : "Direct media downloads work. Install yt-dlp for YouTube, Instagram, and Facebook links.";
  } catch {
    backendCard.classList.add("error");
    backendTitle.textContent = "Backend not connected";
    backendText.textContent = "Vercel Python backend build/run nahi ho raha. Full project deploy karein, sirf static drop nahi.";
  }
}

checkBackend();
