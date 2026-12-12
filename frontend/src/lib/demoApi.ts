/**
 * پیاده‌سازی GET روی داده دمو — فقط در حالت DEMO_MODE (GitHub Pages).
 * فیلتر/مرتب‌سازی ساده سمت کلاینت روی public/demo/data.json انجام می‌شود.
 */

import { ApiError } from "@/lib/api";
import { loadDemoData, type DemoData } from "@/lib/demo";

type Params = Record<string, string | number | undefined>;

function str(v: string | number | undefined): string {
  return v === undefined || v === null ? "" : String(v);
}

function matchQ(item: Record<string, unknown>, q: string): boolean {
  if (!q) return true;
  const hay = [item.name, item.brand, item.product_name, item.store_name, item.description]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
  return hay.includes(q.toLowerCase());
}

async function serveDiscounts(params: Params): Promise<unknown[]> {
  const data = await loadDemoData();
  let items = [...data.discounts] as Record<string, unknown>[];

  const status = str(params.status);
  if (status) items = items.filter((d) => d.status === status);
  if (params.product_id) items = items.filter((d) => d.product_id === Number(params.product_id));
  if (params.store_id) items = items.filter((d) => d.store_id === Number(params.store_id));
  const q = str(params.q);
  if (q) items = items.filter((d) => matchQ(d, q));
  const minPercent = params.min_percent ? Number(params.min_percent) : null;
  if (minPercent !== null) {
    items = items.filter((d) => {
      const pct =
        (d.computed_percent as number | null) ??
        (d.discount_percent as number | null) ??
        0;
      return pct >= minPercent;
    });
  }
  if (params.category_id) {
    const catId = Number(params.category_id);
    const productIds = new Set(
      data.products.filter((p) => p.category_id === catId).map((p) => p.id)
    );
    items = items.filter((d) => d.product_id != null && productIds.has(d.product_id as number));
  }
  if (params.ending_within_days !== undefined && str(params.ending_within_days) !== "") {
    const limit = new Date(Date.now() + Number(params.ending_within_days) * 86_400_000);
    items = items.filter((d) => d.end_date && new Date(d.end_date as string) <= limit);
  }

  const sort = str(params.sort) || "newest";
  const pctOf = (d: Record<string, unknown>) =>
    (d.computed_percent as number | null) ?? (d.discount_percent as number | null) ?? 0;
  if (sort === "highest_percent") items.sort((a, b) => pctOf(b) - pctOf(a));
  else if (sort === "lowest_price")
    items.sort((a, b) => ((a.new_price as number) ?? 1e15) - ((b.new_price as number) ?? 1e15));
  else if (sort === "ending_soon")
    items.sort((a, b) => {
      const ae = a.end_date ? new Date(a.end_date as string).getTime() : Infinity;
      const be = b.end_date ? new Date(b.end_date as string).getTime() : Infinity;
      return ae - be;
    });
  else items.sort((a, b) => (b.created_at as string).localeCompare(a.created_at as string));

  const limit = params.limit ? Number(params.limit) : undefined;
  return limit ? items.slice(0, limit) : items;
}

function serveDiscount(data: DemoData, id: number): unknown {
  const d = data.discounts.find((x) => x.id === id);
  if (!d) throw new ApiError(404, "تخفیف یافت نشد");
  return d;
}

export async function demoGet<T>(path: string, params?: Params): Promise<T> {
  const data = await loadDemoData();
  const p = params || {};

  // مسیرهای نیازمند Backend → در دمو غیرفعال
  if (
    path.startsWith("/auth") ||
    path.startsWith("/admin") ||
    path.startsWith("/ocr") ||
    path.startsWith("/review-queue") ||
    path.startsWith("/collector-runs") ||
    path.startsWith("/favorites") ||
    path.startsWith("/push")
  ) {
    throw new ApiError(403, "در نسخه دمو GitHub Pages فقط بخش‌های عمومی فعال است");
  }

  // /stores
  if (path === "/stores") {
    let stores = [...data.stores];
    if (str(p.active_only) !== "false") stores = stores.filter((s) => s.is_active);
    const q = str(p.q);
    if (q) stores = stores.filter((s) => matchQ(s, q));
    return stores as T;
  }
  const storeMatch = path.match(/^\/stores\/(\d+)$/);
  if (storeMatch) {
    const store = data.stores.find((s) => s.id === Number(storeMatch[1]));
    if (!store) throw new ApiError(404, "فروشگاه یافت نشد");
    return store as T;
  }

  // /categories
  if (path === "/categories") return data.categories as T;

  // /products...
  if (path === "/products") {
    let products = [...data.products];
    const q = str(p.q);
    if (q) products = products.filter((x) => matchQ(x, q));
    if (p.brand) products = products.filter((x) => x.brand === p.brand);
    if (p.category_id) products = products.filter((x) => x.category_id === Number(p.category_id));
    const limit = p.limit ? Number(p.limit) : undefined;
    return (limit ? products.slice(0, limit) : products) as T;
  }
  const priceHistoryMatch = path.match(/^\/products\/(\d+)\/price-history$/);
  if (priceHistoryMatch) {
    return (data.price_history[priceHistoryMatch[1]] || []) as T;
  }
  const insightsMatch = path.match(/^\/products\/(\d+)\/insights$/);
  if (insightsMatch) {
    const insights = data.insights[insightsMatch[1]];
    if (!insights) throw new ApiError(404, "محصول یافت نشد");
    return insights as T;
  }
  const pricesMatch = path.match(/^\/products\/(\d+)\/prices$/);
  if (pricesMatch) {
    const insights = data.insights[pricesMatch[1]];
    return ((insights?.current_prices as unknown[]) || []) as T;
  }
  const productMatch = path.match(/^\/products\/(\d+)$/);
  if (productMatch) {
    const product = data.products.find((x) => x.id === Number(productMatch[1]));
    if (!product) throw new ApiError(404, "محصول یافت نشد");
    return product as T;
  }

  // /discounts
  if (path === "/discounts") return (await serveDiscounts(p)) as T;
  const discountMatch = path.match(/^\/discounts\/(\d+)$/);
  if (discountMatch) return serveDiscount(data, Number(discountMatch[1])) as T;

  throw new ApiError(404, `مسیر دمو پشتیبانی نمی‌شود: ${path}`);
}
