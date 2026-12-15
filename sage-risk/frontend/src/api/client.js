// All calls to the FastAPI backend. Every failed call throws an ApiError whose .error is
// the backend's {code, message, issues?, total?} object.

const BASE_URL = "/api";

export const TEMPLATE_URL = `${BASE_URL}/template.xlsx`;

export class ApiError extends Error {
  constructor(error) {
    super(error.message);
    this.error = error;
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(BASE_URL + path, { credentials: "same-origin", ...options });
  } catch {
    throw new ApiError({ message: "Server tidak dapat dihubungi" });
  }

  if (!response.ok) {
    let body = {};
    try {
      body = await response.json();
    } catch {
      // the body was not JSON, keep the general message
    }
    throw new ApiError(body.error || { message: "Terjadi kesalahan pada server" });
  }
  return response;
}

export async function uploadFile(file) {
  const form = new FormData();
  form.append("file", file);
  const response = await request("/upload", { method: "POST", body: form });
  return response.json();
}

export async function loadSampleData() {
  const response = await request("/sample", { method: "POST" });
  return response.json();
}

export async function runPrediction() {
  const response = await request("/predict", { method: "POST" });
  return response.json();
}

export async function getStudents({ q, risk, program, sort, dir }) {
  const query = new URLSearchParams({ q, risk, program, sort, dir });
  const response = await request(`/students?${query}`);
  return response.json();
}

export async function getStudent(uuid) {
  const response = await request(`/students/${encodeURIComponent(uuid)}`);
  return response.json();
}

export async function clearSession() {
  await request("/session", { method: "DELETE" });
}
