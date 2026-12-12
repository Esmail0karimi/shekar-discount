"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Category, Discount, Store } from "@/lib/types";
import { apiGet } from "@/lib/api";
import DiscountCard from "@/components/DiscountCard";
import LastUpdated from "@/components/LastUpdated";
import NotifyButton from "@/components/NotifyButton";
import { EmptyState, ErrorState, Loading } from "@/components/States";
import { toFa } from "@/lib/format";

export default function HomePage() {
  const [discounts, setDiscounts] = useState<Discount[]>([]);
  const [endingSoon, setEndingSoon] = useState<Discount[]>([]);
  const [stores, setStores] = useState<Store[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [newest, ending, storeList, cats] = await Promise.all([
        apiGet<Discount[]>("/discounts", { status: "active", sort: "newest", limit: 12 }),
        apiGet<Discount[]>("/discounts", { status: "active", sort: "ending_soon", limit: 6 }),
        apiGet<Store[]>("/stores"),
        apiGet<Category[]>("/categories"),
      ]);
      setDiscounts(newest);
      setEndingSoon(ending.filter((d) => d.end_date));
      setStores(storeList);
      setCategories(cats);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  const highest = [...discounts]
    .sort((a, b) => (b.computed_percent ?? b.discount_percent ?? 0) - (a.computed_percent ?? a.discount_percent ?? 0))
    .slice(0, 6);

  return (
    <div className="space-y-8">
      <section className="rounded-3xl bg-gradient-to-l from-teal-700 to-teal-600 p-6 text-white sm:p-8">
        <h1 className="text-xl font-black sm:text-2xl">همه تخفیف‌های ساری، در یک صفحه</h1>
        <p className="mt-2 max-w-xl text-sm text-teal-50">
          قیمت محصولات را بین فروشگاه‌ها مقایسه کنید، تخفیف واقعی را از تبلیغاتی تشخیص دهید و بهترین خرید را
          انجام دهید.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3 text-xs">
          <span className="rounded-lg bg-white/15 px-2.5 py-1 font-bold">
            {toFa(stores.length)} فروشگاه فعال
          </span>
          <span className="rounded-lg bg-white/15 px-2.5 py-1 font-bold">
            {toFa(discounts.length)} تخفیف جدید
          </span>
          <span className="rounded-lg bg-white/15 px-2.5 py-1 font-bold">
            {toFa(categories.length)} دسته‌بندی
          </span>
          <span className="rounded-lg bg-white/15 p-1">
            <NotifyButton className="[&_button]:bg-white/15 [&_button]:text-white [&_button]:hover:bg-white/25" />
          </span>
        </div>
      </section>

      {loading && <Loading />}
      {error && <ErrorState message={error} onRetry={load} />}

      {!loading && !error && (
        <>
          {categories.length > 0 && (
            <section>
              <div className="section-title">
                <h2>دسته‌بندی محصولات</h2>
              </div>
              <div className="flex flex-wrap gap-2">
                {categories.map((c) => (
                  <Link
                    key={c.id}
                    href={`/products?category=${c.id}`}
                    className="card px-4 py-2 text-sm font-bold text-slate-700 hover:text-teal-700"
                  >
                    {c.name}
                  </Link>
                ))}
              </div>
            </section>
          )}

          <section>
            <div className="section-title">
              <h2>تخفیف‌های جدید</h2>
              <Link href="/products?sort=newest" className="text-xs font-bold text-teal-700">
                مشاهده همه
              </Link>
            </div>
            {discounts.length === 0 ? (
              <EmptyState
                title="فعلاً تخفیف فعالی ثبت نشده است"
                hint="داده‌های نمایش‌داده‌شده در حالت توسعه آزمایشی هستند"
              />
            ) : (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {discounts.map((d) => (
                  <DiscountCard key={d.id} discount={d} />
                ))}
              </div>
            )}
          </section>

          {highest.length > 0 && (
            <section>
              <div className="section-title">
                <h2>بیشترین درصد تخفیف</h2>
                <Link href="/products?sort=highest_percent" className="text-xs font-bold text-teal-700">
                  مشاهده همه
                </Link>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {highest.map((d) => (
                  <DiscountCard key={d.id} discount={d} />
                ))}
              </div>
            </section>
          )}

          {endingSoon.length > 0 && (
            <section>
              <div className="section-title">
                <h2>نزدیک به پایان تخفیف</h2>
                <Link href="/products?sort=ending_soon" className="text-xs font-bold text-teal-700">
                  مشاهده همه
                </Link>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {endingSoon.map((d) => (
                  <DiscountCard key={d.id} discount={d} />
                ))}
              </div>
            </section>
          )}

          <section>
            <div className="section-title">
              <h2>فروشگاه‌های محبوب</h2>
              <Link href="/stores" className="text-xs font-bold text-teal-700">
                مشاهده همه
              </Link>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
              {stores.slice(0, 8).map((s) => (
                <Link key={s.id} href={`/stores/${s.slug}`} className="card p-4 hover:ring-teal-300">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-50 font-black text-teal-700">
                    {s.name.charAt(0)}
                  </div>
                  <p className="mt-2 text-sm font-extrabold text-slate-800">{s.name}</p>
                  <p className="text-[11px] text-slate-400">{toFa(s.branch_count)} شعبه فعال</p>
                </Link>
              ))}
            </div>
          </section>

          <div className="flex justify-center">
            <LastUpdated />
          </div>
        </>
      )}
    </div>
  );
}
