import "server-only";

const API_URL = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";

export function api(path: string, init: RequestInit = {}) {
  return fetch(`${API_URL}/api/v1${path}`, { ...init, cache: "no-store" });
}