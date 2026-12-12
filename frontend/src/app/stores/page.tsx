"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Store } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { timeAgo, toFa } from "@/lib/format";
import { EmptyState, ErrorState, Loading } from "@/components/States";

export default function StoresPage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      setStores(await apiGet<Store[]>("/stores"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const filtered = stores.filter((s) => !q || s.name.includes(q) || (s.description || "").includes(q));

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-black text-slate-800">فروشگاه‌ها</h1>
      <input
        className="input max-w-md"
        placeholder="جست‌وجوی نام فروشگاه..."
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      {loading && <Loading />}
      {error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && filtered.length === 0 && <EmptyState title="فروشگاهی پیدا نشد" />}
      {!loading && !error && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((s) => (
            <Link key={s.id} href={`/stores/${s.slug}`} className="card p-4 hover:ring-teal-300">
              <div className="flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-50 text-lg font-black text-teal-700">
                  {s.name.charAt(0)}
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-extrabold text-slate-800">{s.name}</p>
                  <p className="text-[11px] text-slate-400">{toFa(s.branch_count)} شعبه فعال</p>
                </div>
              </div>
              {s.description && (
                <p className="mt-2 line-clamp-2 text-xs text-slate-500">{s.description}</p>
              )}
              {s.address && <p className="mt-1 truncate text-[11px] text-slate-400">📍 {s.address}</p>}
              <p className="mt-2 text-[11px] text-slate-400">آخرین بررسی: {timeAgo(s.last_checked_at)}</p>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
