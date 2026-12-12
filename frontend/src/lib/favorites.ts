"use client";

export type FavoriteEntry = {
  key: string; // "p:<id>" برای محصول، "d:<id>" برای تخفیف، "s:<id>" برای فروشگاه
  kind: "product" | "discount" | "store";
  id: number;
  label: string;
  addedAt: number;
};

const STORAGE_KEY = "shekar-favorites";
const listeners = new Set<(items: FavoriteEntry[]) => void>();

export function getFavorites(): FavoriteEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as FavoriteEntry[]) : [];
  } catch {
    return [];
  }
}

function persist(items: FavoriteEntry[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    /* حافظه پر است */
  }
  listeners.forEach((cb) => cb(items));
}

export function isFavorite(kind: "product" | "discount", id: number): boolean {
  return getFavorites().some((f) => f.key === `${kind === "product" ? "p" : "d"}:${id}`);
}

export function toggleFavorite(
  kind: "product" | "discount",
  id: number,
  label: string
): boolean {
  const key = `${kind === "product" ? "p" : "d"}:${id}`;
  const items = getFavorites();
  const exists = items.some((f) => f.key === key);
  const next = exists
    ? items.filter((f) => f.key !== key)
    : [...items, { key, kind, id, label, addedAt: Date.now() }];
  persist(next);
  return !exists;
}

export function subscribeFavorites(cb: (items: FavoriteEntry[]) => void): () => void {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

/** همگام‌سازی علاقه‌مندی‌های محلی با حساب کاربری (فقط هنگام ورود). */
export async function syncLocalFavorites(): Promise<void> {
  const { API_URL } = await import("@/lib/api");
  const { getUserToken } = await import("@/lib/auth");
  const token = getUserToken();
  if (!token) return;
  const items = getFavorites();
  if (!items.length) return;
  try {
    await fetch(`${API_URL}/api/v1/favorites/sync`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        items: items.map((i) => ({ kind: i.kind, target_id: i.id, label: i.label })),
      }),
    });
  } catch {
    /* همگام‌سازی در صورت خطا بعداً دوباره تلاش می‌شود */
  }
}

/** دریافت علاقه‌مندی‌های سرور (در صورت ورود). */
export async function fetchServerFavorites(): Promise<FavoriteEntry[]> {
  const { API_URL } = await import("@/lib/api");
  const { getUserToken } = await import("@/lib/auth");
  const token = getUserToken();
  if (!token) return [];
  try {
    const res = await fetch(`${API_URL}/api/v1/favorites`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return [];
    const rows = (await res.json()) as {
      kind: "product" | "discount" | "store";
      target_id: number;
      label?: string | null;
    }[];
    return rows.map((r) => ({
      key: `${r.kind === "product" ? "p" : r.kind === "discount" ? "d" : "s"}:${r.target_id}`,
      kind: r.kind,
      id: r.target_id,
      label: r.label || "",
      addedAt: Date.now(),
    }));
  } catch {
    return [];
  }
}
