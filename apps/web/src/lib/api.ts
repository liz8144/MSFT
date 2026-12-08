import type { ApiResponse } from "./types";

export async function getApi<T>(path: string, signal?: AbortSignal): Promise<ApiResponse<T>> {
  const response = await fetch(`/api${path}`, { signal, cache: "no-store" });
  if (!response.ok) {
    throw new Error(response.status === 502 || response.status === 500 || response.status === 503
      ? "The financial data service is unavailable. Check that FastAPI is running on port 8000."
      : `Unable to load financial data (HTTP ${response.status}).`);
  }
  return response.json();
}
