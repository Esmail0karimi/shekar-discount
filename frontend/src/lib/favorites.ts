"use client";

export type FavoriteEntry = {
  key: string; // "p:<id>" برای محصول، "d:<id>" برای تخفیف
  kind: "product" | "discount";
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
