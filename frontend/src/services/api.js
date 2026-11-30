const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch {
    throw new Error("Unable to reach SmartCampus API. Check that the backend is running and the API URL is correct.");
  }

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const detail = typeof payload === "object" && payload !== null
      ? payload.detail
      : payload;
    const message = typeof detail === "string"
      ? detail
      : detail?.message || JSON.stringify(detail) || "The request failed.";
    throw new Error(message);
  }
  return payload;
}

export function checkHealth() {
  return request("/health");
}

export function sendChatMessage(question) {
  const params = new URLSearchParams({ retrieve_k: "10", rerank_k: "3" });
  return request(`/api/v1/chat?${params.toString()}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
}

export function uploadDocument(file) {
  const formData = new FormData();
  formData.append("uploaded_file", file);
  return request("/api/v1/documents/upload", {
    method: "POST",
    body: formData,
  });
}
