function getApiBase(): string {
  const configured = (process.env.NEXT_PUBLIC_API_URL || "").trim().replace(/\/$/, "");
  // Same-origin mode (used on Vercel Services where /api/* rewrites to FastAPI)
  if (configured === "same-origin" || configured === "/") {
    return "";
  }
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    const isRemoteHost = host !== "localhost" && host !== "127.0.0.1" && host !== "::1";
    const configuredIsLocal =
      !configured || configured.includes("localhost") || configured.includes("127.0.0.1");
    if (isRemoteHost && configuredIsLocal) {
      // On HTTPS hosted domains (e.g. *.vercel.app), default to same-origin /api rewrite
      if (window.location.protocol === "https:") {
        return "";
      }
      return `${window.location.protocol}//${host}:8000`;
    }
  }
  return configured || "http://localhost:8000";
}

const TOKEN_KEY = "lp_access_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage?.getItem(TOKEN_KEY) ?? null;
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) {
      window.localStorage?.setItem(TOKEN_KEY, token);
    } else {
      window.localStorage?.removeItem(TOKEN_KEY);
    }
  } catch {
    // ignore storage access errors in restricted contexts
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiRequest<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let res: Response;
  try {
    res = await fetch(`${getApiBase()}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError("Could not reach the LearnPath AI backend server. Ensure the API is running.", 0);
  }

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") msg = data.detail;
      else if (Array.isArray(data?.detail)) msg = data.detail.map((d: { msg?: string }) => d.msg).join(", ");
    } catch {
      // ignore non-JSON body
    }
    throw new ApiError(msg, res.status);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  get: <T>(path: string) => apiRequest<T>(path, { method: "GET" }),
  post: <T>(path: string, body?: unknown) =>
    apiRequest<T>(path, {
      method: "POST",
      body: body instanceof FormData ? body : body !== undefined ? JSON.stringify(body) : undefined,
    }),
  patch: <T>(path: string, body?: unknown) =>
    apiRequest<T>(path, {
      method: "PATCH",
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),
  del: <T>(path: string) => apiRequest<T>(path, { method: "DELETE" }),
};
