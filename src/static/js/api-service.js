/**
 * Generic API request handler for the AR demo frontend.
 * Adapted from the TiezAccountingWebApp src/static/js/api-service.js
 * (auth handling removed for the MVP demo).
 */

const API_BASE_URL = "/api/v1";

async function apiRequest(endpoint, method = "GET", data = null) {
  const config = { method, headers: { "Content-Type": "application/json" } };
  if (data && method !== "GET") {
    config.body = JSON.stringify(data);
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, config);
  } catch (error) {
    console.error("Network error:", error);
    throw new Error("Network error — is the API running?");
  }

  const contentType = response.headers.get("content-type") || "";
  const result = contentType.includes("application/json")
    ? await response.json()
    : null;

  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    if (result && result.detail) {
      if (Array.isArray(result.detail)) {
        message = result.detail
          .map((err) => {
            const field = err.loc ? err.loc.join(".") : "unknown";
            return `${field}: ${err.msg}`;
          })
          .join("; ");
      } else if (typeof result.detail === "string") {
        message = result.detail;
      }
    }
    console.error("API error:", message);
    throw new Error(message);
  }

  return result;
}

function formatMoney(amount) {
  return `PHP ${Number(amount).toLocaleString("en-PH", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function formatDate(value) {
  return value ? String(value).slice(0, 10) : "";
}

function toast(message, isError = false) {
  const element = document.getElementById("toast");
  if (!element) return;
  element.textContent = message;
  element.classList.toggle("error", isError);
  element.hidden = false;
  clearTimeout(element._timer);
  element._timer = setTimeout(() => {
    element.hidden = true;
  }, 4000);
}

async function runAction(handler) {
  try {
    await handler();
  } catch (error) {
    toast(error.message, true);
  }
}

function statusBadge(status) {
  return `<span class="status-badge ${status}">${status.replace("_", " ")}</span>`;
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Render a PDF blob inline in the shared #pdfViewerModal.
 * Falls back to download if the modal is not present on the page.
 * Blob URLs render reliably in Chrome's PDF viewer and carry no
 * X-Frame-Options headers that could block the preview.
 */
function renderPdfInModal(blob, filename) {
  const modalEl = document.getElementById("pdfViewerModal");
  const bodyEl = document.getElementById("pdfPreviewContainer");

  if (!modalEl || !bodyEl || typeof modalEl.showModal !== "function") {
    downloadBlob(blob, filename);
    return;
  }

  const blobUrl = URL.createObjectURL(blob);
  const titleEl = document.getElementById("pdfViewerTitle");
  if (titleEl) titleEl.textContent = filename;

  bodyEl.innerHTML = `
    <div class="pdf-embed">
      <embed src="${blobUrl}" type="application/pdf" width="100%" height="100%" />
    </div>`;

  const downloadBtn = document.getElementById("downloadPdfBtn");
  if (downloadBtn) {
    downloadBtn.onclick = () => downloadBlob(blob, filename);
  }

  modalEl.querySelectorAll("[data-pdf-close]").forEach((button) => {
    button.addEventListener("click", () => modalEl.close());
  });
  modalEl.addEventListener(
    "close",
    () => {
      URL.revokeObjectURL(blobUrl);
      if (titleEl) titleEl.textContent = "PDF Preview";
    },
    { once: true }
  );

  modalEl.showModal();
}

async function _downloadPDFReport(url, filename) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${url}`);
  } catch (error) {
    console.error("Network error:", error);
    throw new Error("Network error — is the API running?");
  }

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const err = await response.json();
      detail = err.detail || detail;
    } catch {
      // non-JSON error body
    }
    throw new Error(`Failed to generate report (${response.status}): ${detail}`);
  }

  const blob = await response.blob();
  renderPdfInModal(blob, filename);
}
