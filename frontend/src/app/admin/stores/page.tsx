"use client";

import { useCallback, useEffect, useState } from "react";
import type { Branch, Store, StoreDetail } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { adminRequest } from "@/lib/admin";
import { timeAgo, toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

const emptyStore = {
  name: "",
  slug: "",
  description: "",
  address: "",
  phone: "",
  website: "",
  telegram_channel: "",
  logo_url: "",
  lat: "",
  lng: "",
  is_active: true,
};

const emptyBranch = {
  name: "",
  address: "",
  phone: "",
  working_hours: "",
  lat: "",
  lng: "",
  is_active: true,
};

export default function AdminStoresPage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [storeForm, setStoreForm] = useState<typeof emptyStore | null>(null);
  const [editingStoreId, setEditingStoreId] = useState<number | null>(null);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<StoreDetail | null>(null);
  const [branchForm, setBranchForm] = useState<typeof emptyBranch | null>(null);
  const [editingBranchId, setEditingBranchId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setStores(await apiGet<Store[]>("/stores", { active_only: "false" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function openDetail(storeId: number) {
    setExpandedId(storeId);
    setDetail(null);
    setBranchForm(null);
    setEditingBranchId(null);
    try {
      setDetail(await apiGet<StoreDetail>(`/stores/${storeId}`));
    } catch (e) {
      alert(e instanceof Error ? e.message : "خطا در دریافت شعب");
    }
  }

  async function saveStore(e: React.FormEvent) {
    e.preventDefault();
    if (!storeForm) return;
    setBusy(true);
    setNotice(null);
    try {
      const payload = {
        name: storeForm.name,
        slug: storeForm.slug,
        description: storeForm.description || null,
        address: storeForm.address || null,
        phone: storeForm.phone || null,
        website: storeForm.website || null,
        telegram_channel: storeForm.telegram_channel || null,
        logo_url: storeForm.logo_url || null,
        lat: storeForm.lat ? Number(storeForm.lat) : null,
        lng: storeForm.lng ? Number(storeForm.lng) : null,
        is_active: storeForm.is_active,
      };
      if (editingStoreId) {
        await adminRequest("PATCH", `/stores/${editingStoreId}`, payload);
        setNotice("فروشگاه ویرایش شد");
      } else {
        await adminRequest("POST", "/stores", payload);
        setNotice("فروشگاه اضافه شد");
      }
      setStoreForm(null);
      setEditingStoreId(null);
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در ذخیره");
    } finally {
      setBusy(false);
    }
  }

  async function toggleStore(store: Store) {
    try {
      await adminRequest("PATCH", `/stores/${store.id}`, {
        name: store.name,
        slug: store.slug,
        description: store.description,
        address: store.address,
        phone: store.phone,
        website: store.website,
        telegram_channel: store.telegram_channel,
        logo_url: store.logo_url,
        lat: store.lat,
        lng: store.lng,
        is_active: !store.is_active,
      });
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در تغییر وضعیت");
    }
  }

  async function saveBranch(e: React.FormEvent) {
    e.preventDefault();
    if (!branchForm || !expandedId) return;
    setBusy(true);
    try {
      const payload = {
        name: branchForm.name,
        address: branchForm.address || null,
        phone: branchForm.phone || null,
        working_hours: branchForm.working_hours || null,
        lat: branchForm.lat ? Number(branchForm.lat) : null,
        lng: branchForm.lng ? Number(branchForm.lng) : null,
        is_active: branchForm.is_active,
      };
      if (editingBranchId) {
        await adminRequest("PATCH", `/branches/${editingBranchId}`, payload);
        setNotice("شعبه ویرایش شد");
      } else {
        await adminRequest("POST", `/stores/${expandedId}/branches`, payload);
        setNotice("شعبه اضافه شد");
      }
      setBranchForm(null);
      setEditingBranchId(null);
      await openDetail(expandedId);
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در ذخیره شعبه");
    } finally {
      setBusy(false);
    }
  }

  async function toggleBranch(branch: Branch) {
    if (!expandedId) return;
    try {
      await adminRequest("PATCH", `/branches/${branch.id}`, {
        name: branch.name,
        address: branch.address,
        phone: branch.phone,
        working_hours: branch.working_hours,
        lat: branch.lat,
        lng: branch.lng,
        is_active: !branch.is_active,
      });
      await openDetail(expandedId);
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در تغییر وضعیت شعبه");
    }
  }

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-black text-slate-800">مدیریت فروشگاه‌ها</h1>
        <button
          className="btn-primary text-xs"
          onClick={() => {
            setStoreForm({ ...emptyStore });
            setEditingStoreId(null);
          }}
        >
          + افزودن فروشگاه
        </button>
      </div>

      {notice && <div className="rounded-xl bg-teal-50 px-4 py-2 text-xs font-bold text-teal-700">{notice}</div>}

      {storeForm && (
        <form onSubmit={saveStore} className="card grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
          <h2 className="text-sm font-black text-slate-800 sm:col-span-2">
            {editingStoreId ? "ویرایش فروشگاه" : "فروشگاه جدید"}
          </h2>
          <label className="text-xs font-bold text-slate-500">
            نام فروشگاه *
            <input
              required
              className="input mt-1"
              value={storeForm.name}
              onChange={(e) => setStoreForm({ ...storeForm, name: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            اسلاگ (انگلیسی، فقط حروف و خط تیره) *
            <input
              required
              pattern="[a-z0-9-]+"
              className="input mt-1"
              dir="ltr"
              value={storeForm.slug}
              onChange={(e) => setStoreForm({ ...storeForm, slug: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500 sm:col-span-2">
            توضیحات
            <textarea
              className="input mt-1"
              rows={2}
              value={storeForm.description || ""}
              onChange={(e) => setStoreForm({ ...storeForm, description: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500 sm:col-span-2">
            آدرس
            <input
              className="input mt-1"
              value={storeForm.address || ""}
              onChange={(e) => setStoreForm({ ...storeForm, address: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            تلفن
            <input
              className="input mt-1"
              dir="ltr"
              value={storeForm.phone || ""}
              onChange={(e) => setStoreForm({ ...storeForm, phone: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            وب‌سایت
            <input
              className="input mt-1"
              dir="ltr"
              placeholder="https://..."
              value={storeForm.website || ""}
              onChange={(e) => setStoreForm({ ...storeForm, website: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            کانال تلگرام
            <input
              className="input mt-1"
              dir="ltr"
              placeholder="https://t.me/..."
              value={storeForm.telegram_channel || ""}
              onChange={(e) => setStoreForm({ ...storeForm, telegram_channel: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            لوگو (URL)
            <input
              className="input mt-1"
              dir="ltr"
              value={storeForm.logo_url || ""}
              onChange={(e) => setStoreForm({ ...storeForm, logo_url: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            عرض جغرافیایی (lat)
            <input
              className="input mt-1"
              dir="ltr"
              value={storeForm.lat || ""}
              onChange={(e) => setStoreForm({ ...storeForm, lat: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            طول جغرافیایی (lng)
            <input
              className="input mt-1"
              dir="ltr"
              value={storeForm.lng || ""}
              onChange={(e) => setStoreForm({ ...storeForm, lng: e.target.value })}
            />
          </label>
          <label className="flex items-center gap-2 text-xs font-bold text-slate-600">
            <input
              type="checkbox"
              checked={storeForm.is_active}
              onChange={(e) => setStoreForm({ ...storeForm, is_active: e.target.checked })}
            />
            فروشگاه فعال باشد
          </label>
          <div className="flex gap-2 sm:col-span-2">
            <button className="btn-primary text-xs" disabled={busy}>
              {busy ? "در حال ذخیره..." : "ذخیره"}
            </button>
            <button
              type="button"
              className="btn-ghost text-xs"
              onClick={() => {
                setStoreForm(null);
                setEditingStoreId(null);
              }}
            >
              انصراف
            </button>
          </div>
        </form>
      )}

      <div className="space-y-2">
        {stores.map((s) => (
          <div key={s.id} className="card p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm font-extrabold text-slate-800">
                  {s.name}{" "}
                  <span className={`badge ${s.is_active ? "bg-teal-50 text-teal-700" : "bg-slate-100 text-slate-500"}`}>
                    {s.is_active ? "فعال" : "غیرفعال"}
                  </span>
                </p>
                <p className="mt-0.5 text-[11px] text-slate-400" dir="ltr">
                  /{s.slug} · {toFa(s.branch_count)} شعبه · آخرین بررسی: {timeAgo(s.last_checked_at)}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  className="btn-ghost text-xs"
                  onClick={() => {
                    setStoreForm({
                      name: s.name,
                      slug: s.slug,
                      description: s.description || "",
                      address: s.address || "",
                      phone: s.phone || "",
                      website: s.website || "",
                      telegram_channel: s.telegram_channel || "",
                      logo_url: s.logo_url || "",
                      lat: s.lat != null ? String(s.lat) : "",
                      lng: s.lng != null ? String(s.lng) : "",
                      is_active: s.is_active,
                    });
                    setEditingStoreId(s.id);
                  }}
                >
                  ویرایش
                </button>
                <button className="btn-ghost text-xs" onClick={() => toggleStore(s)}>
                  {s.is_active ? "غیرفعال‌سازی" : "فعال‌سازی"}
                </button>
                <button
                  className="btn-ghost text-xs"
                  onClick={() => (expandedId === s.id ? setExpandedId(null) : openDetail(s.id))}
                >
                  {expandedId === s.id ? "بستن شعب" : `شعبه‌ها (${toFa(s.branch_count)})`}
                </button>
              </div>
            </div>

            {expandedId === s.id && (
              <div className="mt-3 border-t border-slate-100 pt-3">
                {!detail && <Loading label="در حال بارگذاری شعب..." />}
                {detail && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-xs font-black text-slate-700">شعبه‌ها</h3>
                      <button
                        className="btn-primary text-[11px]"
                        onClick={() => {
                          setBranchForm({ ...emptyBranch });
                          setEditingBranchId(null);
                        }}
                      >
                        + افزودن شعبه
                      </button>
                    </div>

                    {branchForm && (
                      <form onSubmit={saveBranch} className="grid grid-cols-1 gap-3 rounded-xl bg-slate-50 p-3 sm:grid-cols-3">
                        <label className="text-xs font-bold text-slate-500">
                          نام شعبه *
                          <input
                            required
                            className="input mt-1 bg-white"
                            value={branchForm.name}
                            onChange={(e) => setBranchForm({ ...branchForm, name: e.target.value })}
                          />
                        </label>
                        <label className="text-xs font-bold text-slate-500 sm:col-span-2">
                          آدرس
                          <input
                            className="input mt-1 bg-white"
                            value={branchForm.address || ""}
                            onChange={(e) => setBranchForm({ ...branchForm, address: e.target.value })}
                          />
                        </label>
                        <label className="text-xs font-bold text-slate-500">
                          تلفن
                          <input
                            className="input mt-1 bg-white"
                            dir="ltr"
                            value={branchForm.phone || ""}
                            onChange={(e) => setBranchForm({ ...branchForm, phone: e.target.value })}
                          />
                        </label>
                        <label className="text-xs font-bold text-slate-500">
                          ساعت کاری
                          <input
                            className="input mt-1 bg-white"
                            placeholder="۸ تا ۲۲"
                            value={branchForm.working_hours || ""}
                            onChange={(e) => setBranchForm({ ...branchForm, working_hours: e.target.value })}
                          />
                        </label>
                        <label className="text-xs font-bold text-slate-500">
                          lat
                          <input
                            className="input mt-1 bg-white"
                            dir="ltr"
                            value={branchForm.lat || ""}
                            onChange={(e) => setBranchForm({ ...branchForm, lat: e.target.value })}
                          />
                        </label>
                        <label className="text-xs font-bold text-slate-500">
                          lng
                          <input
                            className="input mt-1 bg-white"
                            dir="ltr"
                            value={branchForm.lng || ""}
                            onChange={(e) => setBranchForm({ ...branchForm, lng: e.target.value })}
                          />
                        </label>
                        <label className="flex items-center gap-2 text-xs font-bold text-slate-600">
                          <input
                            type="checkbox"
                            checked={branchForm.is_active}
                            onChange={(e) => setBranchForm({ ...branchForm, is_active: e.target.checked })}
                          />
                          فعال
                        </label>
                        <div className="flex gap-2">
                          <button className="btn-primary text-xs" disabled={busy}>
                            ذخیره
                          </button>
                          <button
                            type="button"
                            className="btn-ghost text-xs"
                            onClick={() => {
                              setBranchForm(null);
                              setEditingBranchId(null);
                            }}
                          >
                            انصراف
                          </button>
                        </div>
                      </form>
                    )}

                    {detail.branches.length === 0 && (
                      <p className="text-xs text-slate-400">شعبه‌ای ثبت نشده است</p>
                    )}
                    {detail.branches.map((b) => (
                      <div
                        key={b.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 p-3"
                      >
                        <div className="min-w-0">
                          <p className="text-xs font-extrabold text-slate-800">
                            {b.name}{" "}
                            <span
                              className={`badge ${b.is_active ? "bg-teal-50 text-teal-700" : "bg-slate-200 text-slate-500"}`}
                            >
                              {b.is_active ? "فعال" : "غیرفعال"}
                            </span>
                          </p>
                          <p className="text-[11px] text-slate-500">{b.address || "بدون آدرس"}</p>
                          <p className="text-[11px] text-slate-400">
                            {b.working_hours ? `ساعت کاری: ${b.working_hours}` : ""}
                            {b.lat != null && b.lng != null ? ` · مختصات: ${toFa(b.lat)}, ${toFa(b.lng)}` : ""}
                          </p>
                        </div>
                        <div className="flex gap-2">
                          <button
                            className="btn-ghost text-[11px]"
                            onClick={() => {
                              setBranchForm({
                                name: b.name,
                                address: b.address || "",
                                phone: b.phone || "",
                                working_hours: b.working_hours || "",
                                lat: b.lat != null ? String(b.lat) : "",
                                lng: b.lng != null ? String(b.lng) : "",
                                is_active: b.is_active,
                              });
                              setEditingBranchId(b.id);
                            }}
                          >
                            ویرایش
                          </button>
                          <button className="btn-ghost text-[11px]" onClick={() => toggleBranch(b)}>
                            {b.is_active ? "غیرفعال" : "فعال"}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
        {stores.length === 0 && <EmptyStores />}
      </div>
    </div>
  );
}

function EmptyStores() {
  return <div className="card p-6 text-center text-sm text-slate-500">فروشگاهی ثبت نشده است</div>;
}
