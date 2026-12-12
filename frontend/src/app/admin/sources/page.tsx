"use client";

import { useCallback, useEffect, useState } from "react";
import type { CollectorRun, Store } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { adminGet, adminRequest } from "@/lib/admin";
import { formatDateTime, timeAgo, toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

type Source = {
  id: number;
  store_id: number;
  name: string;
  source_type: string;
  url?: string | null;
  connector_key?: string | null;
  config?: string | null;
  is_active: boolean;
  interval_minutes: number;
  last_checked_at?: string | null;
  last_status: string;
  last_error?: string | null;
};

const SOURCE_TYPES = [
  { value: "website", label: "وب‌سایت" },
  { value: "online_shop", label: "فروشگاه اینترنتی" },
  { value: "api", label: "API رسمی" },
  { value: "telegram", label: "کانال تلگرام" },
  { value: "social", label: "شبکه اجتماعی" },
  { value: "catalog", label: "کاتالوگ" },
  { value: "image", label: "تصویر تبلیغاتی" },
  { value: "manual", label: "دستی" },
];

const INTERVALS = [
  { value: 30, label: "هر ۳۰ دقیقه" },
  { value: 60, label: "هر ۱ ساعت" },
  { value: 360, label: "هر ۶ ساعت" },
  { value: 1440, label: "روزانه" },
];

const emptySource = {
  store_id: "",
  name: "",
  source_type: "website",
  url: "",
  connector_key: "",
  config: "",
  interval_minutes: "360",
  is_active: true,
};

const STATUS_LABEL: Record<string, { text: string; cls: string }> = {
  ok: { text: "سالم", cls: "bg-teal-50 text-teal-700" },
  error: { text: "خطا", cls: "bg-rose-50 text-rose-700" },
  disabled: { text: "غیرفعال", cls: "bg-slate-100 text-slate-500" },
  unknown: { text: "بررسی نشده", cls: "bg-amber-50 text-amber-700" },
};

export default function AdminSourcesPage() {
  const [sources, setSources] = useState<Source[]>([]);
  const [stores, setStores] = useState<Store[]>([]);
  const [runs, setRuns] = useState<CollectorRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState<typeof emptySource | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [runningId, setRunningId] = useState<number | null>(null);
  const [showRuns, setShowRuns] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, st, r] = await Promise.all([
        apiGet<Source[]>("/sources"),
        apiGet<Store[]>("/stores", { active_only: "false" }),
        adminGet<CollectorRun[]>("/collector-runs?limit=20").catch(() => [] as CollectorRun[]),
      ]);
      setSources(s);
      setStores(st);
      setRuns(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setBusy(true);
    try {
      const payload = {
        store_id: Number(form.store_id),
        name: form.name,
        source_type: form.source_type,
        url: form.url || null,
        connector_key: form.connector_key || null,
        config: form.config || null,
        interval_minutes: Number(form.interval_minutes),
        is_active: form.is_active,
      };
      if (editingId) {
        await adminRequest("PATCH", `/sources/${editingId}`, payload);
        setNotice("منبع ویرایش شد");
      } else {
        await adminRequest("POST", "/sources", payload);
        setNotice("منبع اضافه شد");
      }
      setForm(null);
      setEditingId(null);
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در ذخیره");
    } finally {
      setBusy(false);
    }
  }

  async function runCheck(source: Source) {
    setRunningId(source.id);
    setNotice(null);
    try {
      const updated = await adminRequest<Source>("POST", `/sources/${source.id}/check`);
      if (updated?.last_status === "ok") {
        setNotice(`«${source.name}» بررسی شد — ردیف‌های جدید به صف تأیید اضافه شدند`);
      } else {
        setNotice(`«${source.name}» خطا داشت: ${updated?.last_error || "نامشخص"}`);
      }
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در اجرای بررسی");
    } finally {
      setRunningId(null);
    }
  }

  async function toggle(source: Source) {
    try {
      await adminRequest("PATCH", `/sources/${source.id}`, {
        store_id: source.store_id,
        name: source.name,
        source_type: source.source_type,
        url: source.url,
        connector_key: source.connector_key,
        config: source.config,
        interval_minutes: source.interval_minutes,
        is_active: !source.is_active,
      });
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در تغییر وضعیت");
    }
  }

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const storeName = (id: number) => stores.find((s) => s.id === id)?.name || `#${id}`;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-black text-slate-800">مدیریت منابع اطلاعاتی</h1>
        <button
          className="btn-primary text-xs"
          onClick={() => {
            setForm({ ...emptySource, store_id: stores[0] ? String(stores[0].id) : "" });
            setEditingId(null);
          }}
          disabled={stores.length === 0}
        >
          + افزودن منبع
        </button>
      </div>

      {notice && <div className="rounded-xl bg-teal-50 px-4 py-2 text-xs font-bold text-teal-700">{notice}</div>}

      {stores.length === 0 && (
        <div className="card p-6 text-center text-sm text-slate-500">
          ابتدا از بخش «فروشگاه‌ها» یک فروشگاه بسازید
        </div>
      )}

      {form && (
        <form onSubmit={save} className="card grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
          <h2 className="text-sm font-black text-slate-800 sm:col-span-3">
            {editingId ? "ویرایش منبع" : "منبع جدید"}
          </h2>
          <label className="text-xs font-bold text-slate-500">
            فروشگاه *
            <select
              required
              className="input mt-1"
              value={form.store_id}
              onChange={(e) => setForm({ ...form, store_id: e.target.value })}
            >
              <option value="">انتخاب کنید</option>
              {stores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-bold text-slate-500">
            نام منبع *
            <input
              required
              className="input mt-1"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            نوع منبع
            <select
              className="input mt-1"
              value={form.source_type}
              onChange={(e) => setForm({ ...form, source_type: e.target.value })}
            >
              {SOURCE_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-bold text-slate-500 sm:col-span-2">
            آدرس منبع (URL)
            <input
              className="input mt-1"
              dir="ltr"
              placeholder="https://..."
              value={form.url || ""}
              onChange={(e) => setForm({ ...form, url: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            کلید Connector
            <select
              className="input mt-1"
              value={form.connector_key || ""}
              onChange={(e) => setForm({ ...form, connector_key: e.target.value })}
            >
              <option value="">— انتخاب کنید —</option>
              <option value="demo">demo — داده آزمایشی</option>
              <option value="json">json — پاسخ JSON با نگاشت فیلدها</option>
              <option value="html_list">html_list — لیست HTML با selector</option>
            </select>
          </label>
          <label className="text-xs font-bold text-slate-500">
            بازه بررسی
            <select
              className="input mt-1"
              value={form.interval_minutes}
              onChange={(e) => setForm({ ...form, interval_minutes: e.target.value })}
            >
              {INTERVALS.map((i) => (
                <option key={i.value} value={i.value}>
                  {i.label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-bold text-slate-500 sm:col-span-3">
            پیکربندی Connector (JSON — برای json و html_list)
            <textarea
              className="input mt-1 font-mono text-[11px]"
              dir="ltr"
              rows={4}
              placeholder='{"items_path":"data.items","fields":{"name":"title","old_price":"oldPrice","new_price":"price"}}'
              value={form.config || ""}
              onChange={(e) => setForm({ ...form, config: e.target.value })}
            />
            <span className="mt-1 block text-[10px] font-normal text-slate-400" dir="rtl">
              json: items_path + fields (name، old_price، new_price، discount_percent، product_name، brand،
              barcode، end_date) · html_list: item_selector + fields با selector CSS
            </span>
          </label>
          <label className="flex items-center gap-2 text-xs font-bold text-slate-600">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
            />
            فعال
          </label>
          <div className="flex gap-2 sm:col-span-3">
            <button className="btn-primary text-xs" disabled={busy}>
              {busy ? "در حال ذخیره..." : "ذخیره"}
            </button>
            <button
              type="button"
              className="btn-ghost text-xs"
              onClick={() => {
                setForm(null);
                setEditingId(null);
              }}
            >
              انصراف
            </button>
          </div>
        </form>
      )}

      <div className="space-y-2">
        {sources.map((src) => {
          const status = STATUS_LABEL[src.last_status] || STATUS_LABEL.unknown;
          return (
            <div key={src.id} className="card p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-sm font-extrabold text-slate-800">
                    {src.name} <span className={`badge ${status.cls}`}>{status.text}</span>
                    {!src.is_active && <span className="badge ms-1 bg-slate-100 text-slate-500">غیرفعال</span>}
                  </p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {storeName(src.store_id)} · {SOURCE_TYPES.find((t) => t.value === src.source_type)?.label} · بازه:{" "}
                    {INTERVALS.find((i) => i.value === src.interval_minutes)?.label ||
                      `${toFa(src.interval_minutes)} دقیقه`}
                    {src.connector_key ? ` · Connector: ${src.connector_key}` : ""}
                  </p>
                  {src.url && (
                    <p className="mt-0.5 truncate text-[11px] text-slate-400" dir="ltr">
                      {src.url}
                    </p>
                  )}
                  <p className="mt-0.5 text-[11px] text-slate-400">
                    آخرین بررسی: {src.last_checked_at ? formatDateTime(src.last_checked_at) : "هرگز"}
                  </p>
                  {src.last_error && (
                    <p className="mt-1 rounded-lg bg-rose-50 p-2 text-[11px] text-rose-700">{src.last_error}</p>
                  )}
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    className="btn-primary text-[11px]"
                    disabled={runningId === src.id}
                    onClick={() => runCheck(src)}
                  >
                    {runningId === src.id ? "در حال بررسی..." : "بررسی الان"}
                  </button>
                  <button
                    className="btn-ghost text-[11px]"
                    onClick={() => {
                      setForm({
                        store_id: String(src.store_id),
                        name: src.name,
                        source_type: src.source_type,
                        url: src.url || "",
                        connector_key: src.connector_key || "",
                        config: src.config || "",
                        interval_minutes: String(src.interval_minutes),
                        is_active: src.is_active,
                      });
                      setEditingId(src.id);
                    }}
                  >
                    ویرایش
                  </button>
                  <button className="btn-ghost text-[11px]" onClick={() => toggle(src)}>
                    {src.is_active ? "غیرفعال" : "فعال"}
                  </button>
                </div>
              </div>
            </div>
          );
        })}
        {sources.length === 0 && (
          <div className="card p-6 text-center text-sm text-slate-500">منبعی ثبت نشده است</div>
        )}
      </div>

      <section>
        <div className="section-title">
          <h2>لاگ آخرین اجراهای Collector</h2>
          <button className="text-xs font-bold text-teal-700" onClick={() => setShowRuns((v) => !v)}>
            {showRuns ? "بستن" : `نمایش (${toFa(runs.length)})`}
          </button>
        </div>
        {showRuns && (
          <div className="card divide-y divide-slate-100">
            {runs.length === 0 && (
              <p className="p-5 text-center text-sm text-slate-400">هنوز اجرایی ثبت نشده است</p>
            )}
            {runs.map((r) => (
              <div key={r.id} className="flex flex-wrap items-start justify-between gap-2 p-3 text-xs">
                <div className="min-w-0">
                  <p className="font-bold text-slate-700">
                    {r.source_name || `منبع #${r.source_id}`}
                    {r.store_name ? ` — ${r.store_name}` : ""}
                    <span
                      className={`badge ms-2 ${
                        r.status === "success"
                          ? "bg-teal-50 text-teal-700"
                          : r.status === "failed"
                            ? "bg-rose-50 text-rose-600"
                            : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {r.status === "success" ? "موفق" : r.status === "failed" ? "ناموفق" : "جزئی"}
                    </span>
                  </p>
                  <p className="mt-0.5 text-[11px] text-slate-400">
                    {formatDateTime(r.started_at)} · یافت: {toFa(r.found_count)} · جدید: {toFa(r.new_count)}
                    {r.error ? ` · ${r.error}` : ""}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
