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
