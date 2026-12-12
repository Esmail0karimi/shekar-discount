/**
 * حالت دمو (GitHub Pages): پاسخ API از فایل JSON داخلی داده می‌شود.
 * داده‌ها آزمایشی و برچسب‌دار هستند و بدون Backend کار می‌کنند.
 */

export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO === "1";
export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || "";

export interface DemoData {
  _note: string;
  _generated_at: string;
  stores: Record<string, unknown>[];
  categories: Record<string, unknown>[];
  products: Record<string, unknown>[];
  discounts: Record<string, unknown>[];
  price_history: Record<string, unknown[]>;
  insights: Record<string, Record<string, unknown>>;
}

let cached: DemoData | null = null;
let pending: Promise<DemoData> | null = null;

export async function loadDemoData(): Promise<DemoData> {
  if (cached) return cached;
  if (!pending) {
    pending = fetch(`${BASE_PATH}/demo/data.json`)
      .then((r) => {
        if (!r.ok) throw new Error("داده دمو در دسترس نیست");
        return r.json() as Promise<DemoData>;
      })
      .then((data) => {
        cached = data;
        return data;
      });
  }
  return pending;
}
