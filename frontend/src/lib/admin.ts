import { API_URL, ApiError } from "@/lib/api";

export const TOKEN_KEY = "shekar-admin-token";

export function getAdminToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setAdminToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearAdminToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    const detail = body.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d) => d.msg || JSON.stringify(d)).join("، ");
    return JSON.stringify(detail);
  } catch {
    return "خطای ناشناخته";
  }
}

/** درخواست نوشتنی با توکن مدیر */
export async function adminRequest<T>(
  method: "POST" | "PATCH" | "DELETE",
  path: string,
  body?: unknown
): Promise<T | null> {
  const token = getAdminToken();
  if (!token) throw new ApiError(401, "ابتدا وارد شوید");
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) throw new ApiError(res.status, await readError(res));
  if (res.status === 204) return null;
  return (await res.json()) as T;
}

export async function adminLogin(username: string, password: string): Promise<string> {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(`${API_URL}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) throw new ApiError(res.status, await readError(res));
  const data = await res.json();
  setAdminToken(data.access_token);
  return data.access_token as string;
}

/** درخواست خواندنی با توکن مدیر */
export async function adminGet<T>(path: string): Promise<T> {
  const token = getAdminToken();
  if (!token) throw new ApiError(401, "ابتدا وارد شوید");
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new ApiError(res.status, await readError(res));
  return (await res.json()) as T;
}

export async function adminGetStats<T>(): Promise<T> {
  return adminGet<T>("/admin/stats");
}
