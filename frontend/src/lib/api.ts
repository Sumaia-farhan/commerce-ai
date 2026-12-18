import type { AuthPayload, PageMeta } from "@/types/api";

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown,
  ) {
    super(message);
  }
}

export type ApiResult<T> = { data: T; meta?: PageMeta };

type Options = { method?: string; body?: unknown; form?: FormData; csrf?: boolean; retry?: boolean };

// The access token lives in memory only; the refresh token is an HttpOnly cookie the browser holds.
let accessToken: string | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

let refreshing: Promise<AuthPayload | null> | null = null;

/** Exchange the refresh cookie for a new access token. Concurrent callers share one request. */
export function refreshSession(): Promise<AuthPayload | null> {
  refreshing ??= (async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers: { "X-CSRF-Token": readCookie("csrf_token") ?? "" },
      });
      if (!res.ok) {
        accessToken = null;
        return null;
      }
      const payload = (await res.json()).data as AuthPayload;
      accessToken = payload.accessToken;
      return payload;
    } catch {
      return null;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

export async function api<T>(path: string, options: Options = {}): Promise<ApiResult<T>> {
  const headers: Record<string, string> = {};
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  if (options.csrf) headers["X-CSRF-Token"] = readCookie("csrf_token") ?? "";
  let body: BodyInit | undefined;
  if (options.form) {
    body = options.form;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? "GET",
    headers,
    body,
    credentials: "include",
  });

  if (res.status === 401 && accessToken && options.retry !== false) {
    if (await refreshSession()) return api<T>(path, { ...options, retry: false });
  }
  if (res.status === 204) return { data: undefined as T };

  const json = await res.json().catch(() => null);
  if (!res.ok) {
    const error = json?.error;
    throw new ApiError(res.status, error?.code ?? "http_error", error?.message ?? res.statusText, error?.details);
  }
  return { data: json.data as T, meta: json.meta };
}

export function toQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const s = search.toString();
  return s ? `?${s}` : "";
}

/** Media URLs from the API are paths on the API host. */
export function mediaUrl(path: string): string {
  return new URL(path, API_BASE).toString();
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 0 || error.status >= 500) return "Something went wrong. Please try again.";
    return error.message;
  }
  return "Could not reach the server. Please try again.";
}
