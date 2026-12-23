const API_STORAGE_KEY = "nusagizi_api_base";

function normalizeBaseUrl(raw) {
  if (!raw || typeof raw !== "string") return "";
  const trimmed = raw.trim().replace(/\/+$/, "");
  if (!/^https?:\/\//i.test(trimmed)) return "";
  return trimmed;
}

export function getApiBaseUrl() {
  if (typeof window !== "undefined") {
    const params = new URLSearchParams(window.location.search);
    const paramApi = params.get("api");
    if (paramApi === "local" || params.get("reset_api") === "1") {
      try {
        window.localStorage.removeItem(API_STORAGE_KEY);
      } catch {}
      return "";
    }
    const normalizedParam = normalizeBaseUrl(paramApi);
    if (normalizedParam) {
      try {
        window.localStorage.setItem(API_STORAGE_KEY, normalizedParam);
      } catch {}
      return normalizedParam;
    }
    try {
      const saved = normalizeBaseUrl(window.localStorage.getItem(API_STORAGE_KEY));
      if (saved) return saved;
    } catch {}
  }
  return normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL || "");
}

function apiUrl(path) {
  return `${getApiBaseUrl()}${path}`;
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(apiUrl(path), options);
  } catch (error) {
    if (error instanceof TypeError) {
      const activeBase = getApiBaseUrl();
      throw new Error(
        activeBase
          ? `Backend tidak dapat dihubungi di ${activeBase}. Periksa URL atau koneksi internet Anda.`
          : "Backend API tidak dapat dihubungi. Periksa koneksi internet atau status server.",
      );
    }
    throw error;
  }

  const responseText = await response.text();
  let body = {};
  try {
    body = responseText ? JSON.parse(responseText) : {};
  } catch {
    body = {};
  }
  if (!response.ok) {
    if (typeof body.detail === "string") {
      throw new Error(body.detail);
    }
    if (response.status >= 500) {
      throw new Error(
        `Server backend mengalami kesalahan (HTTP ${response.status}). Periksa terminal API.`,
      );
    }
    throw new Error(`Permintaan gagal (HTTP ${response.status}).`);
  }
  return body;
}

export function getHealth() {
  return request("/api/health");
}

export function analyzePhoto({ file, sampleId, demo }) {
  const form = new FormData();
  if (file) {
    form.append("image", file);
  } else if (sampleId) {
    form.append("sample_id", sampleId);
  } else if (demo) {
    form.append("demo_food", demo.food);
    form.append("demo_confidence", String(demo.confidence));
  }
  return request("/api/analyze", { method: "POST", body: form });
}

export function getNutrition(foodName, portionGrams) {
  return request("/api/nutrition", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      food_name: foodName,
      portion_grams: portionGrams,
    }),
  });
}

export function sendFeedback(feedback) {
  return request("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(feedback),
  });
}

export function getGradcam({ file, sampleId }) {
  const form = new FormData();
  if (file) {
    form.append("image", file);
  } else if (sampleId) {
    form.append("sample_id", sampleId);
  }
  return request("/api/gradcam", { method: "POST", body: form });
}

export function getFeedbackExportUrl() {
  return apiUrl("/api/feedback/export?admin=1");
}
