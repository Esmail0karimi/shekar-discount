// در محیط توسعه مقدار از .env.local می‌آید؛ در استقرار (Docker) خالی است
// تا درخواست‌ها نسبت به دامنه فعلی ارسال و توسط Nginx به Backend هدایت شوند.
const API_URL = process.env.NEXT_PUBLIC_API_URL || "";

let lastUpdated: Date | null = null;
const listeners = new Set<(d: Date | null) => void>();

export function getLastUpdated(): Date | null {
  return lastUpdated;
}

export function subscribeLastUpdated(cb: (d: Date | null) => void): () => void {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

function markUpdated() {
  lastUpdated = new Date();
  listeners.forEach((cb) => cb(lastUpdated));
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function apiGet<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  if (process.env.NEXT_PUBLIC_DEMO === "1") {
    const { demoGet } = await import("@/lib/demoApi");
    const result = await demoGet<T>(path, params);
    markUpdated();
    return result;
  }
  const origin = typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
  const url = new URL(`${API_URL}/api/v1${path}`, origin);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") url.searchParams.set(k, String(v));
    });
  }
  let res: Response;
  try {
    res = await fetch(url.toString(), { cache: "no-store" });
  } catch {
    throw new ApiError(0, "اتصال به سرور برقرار نشد (آفلاین؟)");
  }
  if (!res.ok) {
    let detail = "خطای ناشناخته";
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, detail);
  }
  markUpdated();
  return (await res.json()) as T;
}

export async function apiPost<T>(path: string, body?: unknown, token?: string): Promise<T> {
  if (process.env.NEXT_PUBLIC_DEMO === "1") {
    throw new ApiError(403, "در نسخه دمو GitHub Pages فقط مشاهده عمومی فعال است");
  }
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = "خطای ناشناخته";
    try {
      const bodyJson = await res.json();
      detail = bodyJson.detail || detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return (await res.json()) as T;
}

export async function apiPatch<T>(path: string, body: unknown, token: string): Promise<T> {
  if (process.env.NEXT_PUBLIC_DEMO === "1") {
    throw new ApiError(403, "در نسخه دمو GitHub Pages فقط مشاهده عمومی فعال است");
  }
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = "خطای ناشناخته";
    try {
      const bodyJson = await res.json();
      detail = bodyJson.detail || detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return (await res.json()) as T;
}

export { API_URL };
