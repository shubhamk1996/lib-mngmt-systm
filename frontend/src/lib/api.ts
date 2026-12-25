/** The only place that talks to the backend. */
export const DATA_CHANGED_EVENT = "library:changed";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

function readError(body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors.
    return detail.map((item) => `${item.loc?.at(-1)}: ${item.msg}`).join(". ");
  }
  return "Something went wrong. Please try again.";
}

async function request<T>(path: string, method: string, body?: unknown): Promise<T> {
  // The browser sets the multipart header itself for file uploads.
  const isForm = body instanceof FormData;
  const response = await fetch(`/api${path}`, {
    method,
    cache: "no-store",
    headers: body && !isForm ? { "Content-Type": "application/json" } : undefined,
    body: isForm ? body : body ? JSON.stringify(body) : undefined,
  });
  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/")) window.location.assign("/");
    throw new ApiError(readError(data), response.status);
  }
  if (method !== "GET" && !path.startsWith("/auth/")) {
    window.dispatchEvent(new Event(DATA_CHANGED_EVENT));
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path, "GET"),
  post: <T>(path: string, body?: unknown) => request<T>(path, "POST", body),
  put: <T>(path: string, body: unknown) => request<T>(path, "PUT", body),
  delete: <T>(path: string) => request<T>(path, "DELETE"),
};
