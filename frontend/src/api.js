async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Backend tidak dapat dihubungi. Jalankan API dengan: uvicorn backend.main:app --reload",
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
  return "/api/feedback/export?admin=1";
}
