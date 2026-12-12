"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import type { Discount, StoreDetail } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { timeAgo, toFa } from "@/lib/format";
import DiscountCard from "@/components/DiscountCard";
import { ErrorState, Loading } from "@/components/States";

export default function StoreDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const [store, setStore] = useState<StoreDetail | null>(null);
  const [discounts, setDiscounts] = useState<Discount[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const list = await apiGet<{ id: number; slug: string }[]>("/stores");
      const found = list.find((s) => s.slug === slug);
      if (!found) throw new Error("فروشگاه یافت نشد");
      const [detail, disc] = await Promise.all([
        apiGet<StoreDetail>(`/stores/${found.id}`),
        apiGet<Discount[]>("/discounts", { store_id: found.id, status: "active", limit: 50 }),
      ]);
      setStore(detail);
      setDiscounts(disc);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug]);

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!store) return null;

  return (
    <div className="space-y-6">
      <div className="card p-5">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-teal-50 text-2xl font-black text-teal-700">
            {store.name.charAt(0)}
          </div>
          <div>
            <h1 className="text-xl font-black text-slate-800">{store.name}</h1>
            <p className="text-xs text-slate-400">
              {toFa(store.branch_count)} شعبه فعال · آخرین بررسی: {timeAgo(store.last_checked_at)}
            </p>
          </div>
        </div>
        {store.description && <p className="mt-3 text-sm text-slate-600">{store.description}</p>}
        <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
          {store.address && <span>📍 {store.address}</span>}
          {store.phone && <span>📞 {store.phone}</span>}
          {store.website && (
            <a href={store.website} target="_blank" rel="noreferrer" className="text-teal-700 underline">
              وب‌سایت
            </a>
          )}
          {store.telegram_channel && (
            <a
              href={store.telegram_channel}
              target="_blank"
              rel="noreferrer"
              className="text-teal-700 underline"
            >
              کانال تلگرام
            </a>
          )}
        </div>
      </div>

      <section>
        <div className="section-title">
          <h2>شعبه‌ها</h2>
        </div>
        {store.branches.filter((b) => b.is_active).length === 0 ? (
          <div className="card p-5 text-sm text-slate-500">شعبه فعالی ثبت نشده است</div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {store.branches
              .filter((b) => b.is_active)
              .map((b) => (
                <div key={b.id} className="card p-4">
                  <p className="text-sm font-extrabold text-slate-800">{b.name}</p>
                  <p className="mt-1 text-xs text-slate-500">{b.address || "آدرس ثبت نشده"}</p>
                  {b.phone && <p className="text-xs text-slate-400">{b.phone}</p>}
                  {b.working_hours && <p className="text-xs text-slate-400">ساعت کاری: {b.working_hours}</p>}
                  {b.lat && b.lng && (
                    <a
                      href={`https://www.openstreetmap.org/?mlat=${b.lat}&mlon=${b.lng}#map=17/${b.lat}/${b.lng}`}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 inline-block text-xs font-bold text-teal-700"
                    >
                      مشاهده روی نقشه
                    </a>
                  )}
                </div>
              ))}
          </div>
        )}
      </section>

      <section>
        <div className="section-title">
          <h2>تخفیف‌های فعال این فروشگاه</h2>
        </div>
        {discounts.length === 0 ? (
          <div className="card p-6 text-center text-sm text-slate-500">تخفیف فعالی ثبت نشده است</div>
        ) : (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {discounts.map((d) => (
              <DiscountCard key={d.id} discount={d} />
            ))}
          </div>
        )}
      </section>

      <Link href="/stores" className="inline-block text-sm font-bold text-teal-700">
        ← بازگشت به فهرست فروشگاه‌ها
      </Link>
    </div>
  );
}
