"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useState } from "react";
import type { Store, StoreDetail } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { toFa } from "@/lib/format";
import { EmptyState, ErrorState, Loading } from "@/components/States";

const BranchMap = dynamic(() => import("@/components/BranchMap"), {
  ssr: false,
  loading: () => <div className="flex h-[440px] items-center justify-center rounded-2xl bg-white text-sm text-slate-400">در حال بارگذاری نقشه...</div>,
});

interface BranchRow {
  branchId: number;
  branchName: string;
  address: string;
  storeId: number;
  storeName: string;
  storeSlug: string;
  lat: number | null;
  lng: number | null;
}

export default function MapPage() {
  const [rows, setRows] = useState<BranchRow[]>([]);
  const [stores, setStores] = useState<Store[]>([]);
  const [storeFilter, setStoreFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const storeList = await apiGet<Store[]>("/stores");
      const details = await Promise.all(
        storeList.map((s) => apiGet<StoreDetail>(`/stores/${s.id}`).catch(() => null))
      );
      const all: BranchRow[] = [];
      details.forEach((d) => {
        if (!d) return;
        d.branches
          .filter((b) => b.is_active)
          .forEach((b) =>
            all.push({
              branchId: b.id,
              branchName: b.name,
              address: b.address || "",
              storeId: d.id,
              storeName: d.name,
              storeSlug: d.slug,
              lat: b.lat ?? null,
              lng: b.lng ?? null,
            })
          );
      });
      setStores(storeList);
      setRows(all);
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

  const filtered = useMemo(
    () => rows.filter((r) => !storeFilter || String(r.storeId) === storeFilter),
    [rows, storeFilter]
  );
  const withCoords = filtered.filter((r) => r.lat != null && r.lng != null);
  const withoutCoords = filtered.filter((r) => r.lat == null || r.lng == null);

  if (loading) return <Loading label="در حال بارگذاری نقشه شعب..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-black text-slate-800">نقشه شعب فروشگاه‌ها</h1>
          <p className="text-xs text-slate-400">
            {toFa(withCoords.length)} شعبه دارای مختصات از {toFa(filtered.length)} شعبه فعال
          </p>
        </div>
        <select className="input max-w-xs" value={storeFilter} onChange={(e) => setStoreFilter(e.target.value)}>
          <option value="">همه فروشگاه‌ها</option>
          {stores.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </div>

      {withCoords.length === 0 ? (
        <EmptyState
          title="شعبه‌ای با مختصات جغرافیایی ثبت نشده است"
          hint="مختصات شعب را از پنل مدیریت ← فروشگاه‌ها ← شعبه‌ها وارد کنید"
        />
      ) : (
        <BranchMap
          points={withCoords.map((r) => ({
            lat: r.lat as number,
            lng: r.lng as number,
            title: `${r.storeName} — ${r.branchName}`,
            popup: r.address || "بدون آدرس",
          }))}
        />
      )}

      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {filtered.map((r) => (
          <div key={r.branchId} className="card p-3">
            <p className="text-xs font-extrabold text-slate-800">
              {r.storeName} — {r.branchName}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">{r.address || "بدون آدرس"}</p>
            <p className="text-[11px] text-slate-400">
              {r.lat != null && r.lng != null
                ? `مختصات: ${toFa(r.lat)}, ${toFa(r.lng)}`
                : "بدون مختصات — روی نقشه نمایش داده نمی‌شود"}
            </p>
          </div>
        ))}
        {filtered.length === 0 && (
          <div className="card p-6 text-center text-sm text-slate-500 sm:col-span-2 lg:col-span-3">
            شعبه فعالی ثبت نشده است
          </div>
        )}
      </div>
    </div>
  );
}
