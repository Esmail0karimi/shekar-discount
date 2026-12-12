"use client";

import { useSearchParams, useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import type { Category, Discount, Store } from "@/lib/types";
import { apiGet } from "@/lib/api";
import DiscountCard from "@/components/DiscountCard";
import LastUpdated from "@/components/LastUpdated";
import { EmptyState, ErrorState, Loading } from "@/components/States";

const SORTS = [
  { value: "newest", label: "جدیدترین تخفیف" },
  { value: "highest_percent", label: "بیشترین درصد تخفیف" },
  { value: "lowest_price", label: "کمترین قیمت" },
  { value: "ending_soon", label: "نزدیک‌ترین پایان تخفیف" },
];

function ProductsContent() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const [items, setItems] = useState<Discount[]>([]);
  const [stores, setStores] = useState<Store[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const q = searchParams.get("q") || "";
  const storeId = searchParams.get("store") || "";
  const categoryId = searchParams.get("category") || "";
  const minPercent = searchParams.get("min_percent") || "";
  const sort = searchParams.get("sort") || "newest";

  const setParam = useCallback(
    (key: string, value: string) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value) params.set(key, value);
      else params.delete(key);
      router.push(`/products?${params.toString()}`);
    },
    [searchParams, router]
  );

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [list, storeList, catList] = await Promise.all([
        apiGet<Discount[]>("/discounts", {
          status: "active",
          q,
          store_id: storeId,
          category_id: categoryId,
          min_percent: minPercent,
          sort,
          limit: 100,
        }),
        apiGet<Store[]>("/stores"),
        apiGet<Category[]>("/categories"),
      ]);
      setItems(list);
      setStores(storeList);
      setCategories(catList);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }, [q, storeId, categoryId, minPercent, sort]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-black text-slate-800">محصولات و تخفیف‌ها</h1>

      <div className="card grid grid-cols-2 gap-3 p-4 sm:grid-cols-4">
        <label className="col-span-2 text-xs font-bold text-slate-500">
          جست‌وجو
          <input
            className="input mt-1"
            defaultValue={q}
            placeholder="نام محصول یا برند..."
            onBlur={(e) => setParam("q", e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && setParam("q", (e.target as HTMLInputElement).value)}
          />
        </label>
        <label className="text-xs font-bold text-slate-500">
          فروشگاه
          <select className="input mt-1" value={storeId} onChange={(e) => setParam("store", e.target.value)}>
            <option value="">همه فروشگاه‌ها</option>
            {stores.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs font-bold text-slate-500">
          دسته‌بندی
          <select
            className="input mt-1"
            value={categoryId}
            onChange={(e) => setParam("category", e.target.value)}
          >
            <option value="">همه دسته‌ها</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs font-bold text-slate-500">
          حداقل درصد تخفیف
          <input
            className="input mt-1"
            type="number"
            min={0}
            max={100}
            defaultValue={minPercent}
            placeholder="مثلاً ۲۰"
            onBlur={(e) => setParam("min_percent", e.target.value)}
          />
        </label>
        <label className="text-xs font-bold text-slate-500">
          مرتب‌سازی
          <select className="input mt-1" value={sort} onChange={(e) => setParam("sort", e.target.value)}>
            {SORTS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading && <Loading />}
      {error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && items.length === 0 && (
        <EmptyState title="موردی با این فیلترها پیدا نشد" hint="فیلترها را تغییر دهید" />
      )}
      {!loading && !error && items.length > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {items.map((d) => (
            <DiscountCard key={d.id} discount={d} />
          ))}
        </div>
      )}
      <div className="flex justify-center">
        <LastUpdated />
      </div>
    </div>
  );
}

export default function ProductsPage() {
  return (
    <Suspense fallback={<Loading />}>
      <ProductsContent />
    </Suspense>
  );
}
