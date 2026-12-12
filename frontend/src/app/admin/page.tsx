"use client";

import { useCallback, useEffect, useState } from "react";
import type { DashboardStats, Discount, ReportData, ReviewItem } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { adminGet, adminGetStats, adminLogin, adminRequest, getAdminToken } from "@/lib/admin";
import { DEMO_MODE } from "@/lib/demo";
import { formatDateTime, formatPrice, toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

type Tab = "dashboard" | "discounts" | "review" | "reports";

export default function AdminPage() {
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [tab, setTab] = useState<Tab>("dashboard");
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [report, setReport] = useState<ReportData | null>(null);
  const [pending, setPending] = useState<Discount[]>([]);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  useEffect(() => {
    setToken(getAdminToken());
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, d, r] = await Promise.all([
        adminGetStats<DashboardStats>(),
        apiGet<Discount[]>("/discounts", { status: "pending", limit: 50 }),
        apiGet<ReviewItem[]>("/review-queue", { status_filter: "pending" }).catch(() => [] as ReviewItem[]),
      ]);
      setStats(s);
      setPending(d);
      setReviews(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }, []);

  async function loadReport() {
    setLoading(true);
    setError(null);
    try {
      setReport(await adminGet<ReportData>("/admin/reports"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت گزارش");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (token) load();
  }, [token, load]);

  async function login(e: React.FormEvent) {
    e.preventDefault();
    setLoggingIn(true);
    setLoginError(null);
    try {
      await adminLogin(username, password);
      setToken(getAdminToken());
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "خطا در ورود");
    } finally {
      setLoggingIn(false);
    }
  }

  async function decideDiscount(id: number, status: "active" | "rejected") {
    setBusyId(id);
    try {
      await adminRequest("PATCH", `/discounts/${id}/status`, { status });
      setPending((list) => list.filter((d) => d.id !== id));
    } catch (e) {
      alert(e instanceof Error ? e.message : "خطا در انجام عملیات");
    } finally {
      setBusyId(null);
    }
  }

  async function decideReview(id: number, decision: "approved" | "rejected") {
    setBusyId(id);
    try {
      await adminRequest("POST", `/review-queue/${id}/decision`, { decision });
      setReviews((list) => list.filter((r) => r.id !== id));
    } catch (e) {
      alert(e instanceof Error ? e.message : "خطا در انجام عملیات");
    } finally {
      setBusyId(null);
    }
  }

  if (DEMO_MODE) {
    return (
      <div className="card mx-auto mt-8 max-w-lg p-8 text-center">
        <h1 className="text-lg font-black text-slate-800">پنل مدیریت در نسخه دمو غیرفعال است</h1>
        <p className="mt-2 text-sm leading-7 text-slate-500">
          این نسخه روی GitHub Pages فقط بخش‌های عمومی را با داده آزمایشی نشان می‌دهد. پنل مدیریت،
          جمع‌آوری داده و OCR به Backend واقعی نیاز دارند.
        </p>
      </div>
    );
  }

  if (!token) {
    return (
      <form onSubmit={login} className="card mx-auto mt-6 max-w-sm space-y-3 p-6">
        <h1 className="text-lg font-black text-slate-800">ورود به پنل مدیریت</h1>
        <input
          className="input"
          placeholder="نام کاربری"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
        />
        <input
          className="input"
          type="password"
          placeholder="رمز عبور"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
        />
        {loginError && <p className="text-xs font-bold text-rose-600">{loginError}</p>}
        <button className="btn-primary w-full" disabled={loggingIn}>
          {loggingIn ? "در حال ورود..." : "ورود"}
        </button>
        <p className="text-center text-[11px] text-slate-400">
          کاربر پیش‌فرض توسعه: admin / admin123! (در production تغییر دهید)
        </p>
      </form>
    );
  }

  const tabs: { key: Tab; label: string }[] = [
    { key: "dashboard", label: "داشبورد" },
    { key: "discounts", label: `تخفیف‌های در انتظار (${toFa(pending.length)})` },
    { key: "review", label: `صف بررسی (${toFa(reviews.length)})` },
    { key: "reports", label: "گزارش‌گیری" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => {
              setTab(t.key);
              if (t.key === "reports") loadReport();
            }}
            className={`rounded-xl px-4 py-2 text-xs font-bold ${
              tab === t.key ? "bg-teal-700 text-white" : "bg-white text-slate-600 ring-1 ring-slate-200"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading && <Loading />}
      {error && <ErrorState message={error} onRetry={load} />}

      {!loading && tab === "dashboard" && stats && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {[
            { label: "فروشگاه فعال", value: stats.stores },
            { label: "شعبه فعال", value: stats.branches },
            { label: "محصول", value: stats.products },
            { label: "تخفیف فعال", value: stats.active_discounts },
            { label: "تخفیف منقضی", value: stats.expired_discounts },
            { label: "تخفیف جدید (۲۴ ساعت)", value: stats.new_discounts_24h },
            { label: "در انتظار بررسی", value: stats.pending_review },
            { label: "منابع دارای خطا", value: stats.sources_error },
          ].map((card) => (
            <div key={card.label} className="card p-4">
              <p className="text-2xl font-black text-teal-700">{toFa(card.value)}</p>
              <p className="mt-1 text-xs text-slate-500">{card.label}</p>
            </div>
          ))}
          <div className="card col-span-2 p-4 text-xs text-slate-500 sm:col-span-3 lg:col-span-4">
            آخرین اجرای Collector:{" "}
            {stats.last_collector_run ? formatDateTime(stats.last_collector_run) : "هنوز اجرا نشده"} · تعداد منابع:{" "}
            {toFa(stats.sources_total)}
          </div>
        </div>
      )}

      {!loading && tab === "reports" && report && (
        <div className="space-y-4">
          <p className="text-[11px] text-slate-400">
            زمان تولید گزارش: {formatDateTime(report.generated_at)}
          </p>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {Object.entries(report.totals).map(([key, value]) => (
              <div key={key} className="card p-3 text-center">
                <p className="text-lg font-black text-teal-700">{toFa(value)}</p>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  {{
                    stores: "فروشگاه",
                    products: "محصول",
                    active_discounts: "تخفیف فعال",
                    price_records: "رکورد قیمت",
                    collector_runs: "اجرای Collector",
                    sources: "منبع",
                  }[key] || key}
                </p>
              </div>
            ))}
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <section className="card p-4">
              <h3 className="mb-2 text-sm font-black text-slate-800">تخفیف‌ها به تفکیک فروشگاه</h3>
              <div className="space-y-1.5">
                {report.per_store.map((s) => (
                  <div key={s.store_id} className="flex items-center justify-between text-xs">
                    <span className="truncate text-slate-600">{s.store_name}</span>
                    <span className="ms-2 shrink-0 font-bold text-teal-700">
                      {toFa(s.active_discounts)} فعال / {toFa(s.total_discounts)} کل
                    </span>
                  </div>
                ))}
                {report.per_store.length === 0 && (
                  <p className="text-xs text-slate-400">داده‌ای موجود نیست</p>
                )}
              </div>
            </section>

            <section className="card p-4">
              <h3 className="mb-2 text-sm font-black text-slate-800">محصولات پرتخفیف (فعال)</h3>
              <div className="space-y-1.5">
                {report.top_products.map((p) => (
                  <div key={p.product_id} className="flex items-center justify-between text-xs">
                    <span className="truncate text-slate-600">
                      {p.product_name}
                      {p.brand ? ` — ${p.brand}` : ""}
                    </span>
                    <span className="ms-2 shrink-0 font-bold text-teal-700">
                      {toFa(p.active_discounts)} تخفیف
                      {p.min_price ? ` · از ${formatPrice(p.min_price)}` : ""}
                    </span>
                  </div>
                ))}
                {report.top_products.length === 0 && (
                  <p className="text-xs text-slate-400">داده‌ای موجود نیست</p>
                )}
              </div>
            </section>
          </div>

          <section className="card p-4">
            <h3 className="mb-2 text-sm font-black text-slate-800">
              تخفیف‌های فعال بدون اعتبارسنجی قیمت:{" "}
              <span className="text-amber-600">{toFa(report.unverified_discounts)}</span>
            </h3>
            <h3 className="mb-2 mt-4 text-sm font-black text-slate-800">آخرین اجراهای Collector</h3>
            <div className="space-y-1.5">
              {report.recent_runs.map((r) => (
                <div key={r.id} className="flex flex-wrap items-center justify-between text-xs">
                  <span className="text-slate-600">
                    {r.source_name || `منبع #${r.source_id}`} · {formatDateTime(r.started_at)}
                  </span>
                  <span
                    className={`badge ${
                      r.status === "success"
                        ? "bg-teal-50 text-teal-700"
                        : r.status === "failed"
                          ? "bg-rose-50 text-rose-600"
                          : "bg-amber-50 text-amber-700"
                    }`}
                  >
                    {toFa(r.found_count)} یافت / {toFa(r.new_count)} جدید
                  </span>
                </div>
              ))}
              {report.recent_runs.length === 0 && (
                <p className="text-xs text-slate-400">اجرایی ثبت نشده است</p>
              )}
            </div>
          </section>
        </div>
      )}

      {!loading && tab === "discounts" && (
        <div className="space-y-3">
          {pending.length === 0 && (
            <div className="card p-6 text-center text-sm text-slate-500">تخفیفی در انتظار بررسی نیست</div>
          )}
          {pending.map((d) => (
            <div key={d.id} className="card p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-sm font-extrabold text-slate-800">{d.name}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {d.store_name} · {formatPrice(d.old_price, d.currency)} → {formatPrice(d.new_price, d.currency)}
                    {d.discount_percent ? ` · ${toFa(d.discount_percent)}٪ اعلام‌شده` : ""}
                    {d.computed_percent !== null && d.computed_percent !== undefined
                      ? ` · ${toFa(d.computed_percent)}٪ محاسبه‌شده`
                      : ""}
                  </p>
                  <p className="mt-1 text-[11px]">
                    <span
                      className={`badge ${
                        d.verification === "verified" ? "bg-teal-50 text-teal-700" : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {d.verification === "verified" ? "قیمت‌ها اعتبارسنجی شده" : "نیازمند دقت"}
                    </span>
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    disabled={busyId === d.id}
                    onClick={() => decideDiscount(d.id, "active")}
                    className="btn-primary text-xs"
                  >
                    تأیید
                  </button>
                  <button
                    disabled={busyId === d.id}
                    onClick={() => decideDiscount(d.id, "rejected")}
                    className="btn-ghost text-xs text-rose-600"
                  >
                    رد
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && tab === "review" && (
        <div className="space-y-3">
          {reviews.length === 0 && (
            <div className="card p-6 text-center text-sm text-slate-500">موردی در صف بررسی نیست</div>
          )}
          {reviews.map((r) => (
            <div key={r.id} className="card p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-extrabold text-slate-800">{r.title}</p>
                  {r.image_url && (
                    <a href={r.image_url} target="_blank" rel="noreferrer" className="mt-2 inline-block">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={r.image_url}
                        alt="تصویر مورد بررسی"
                        className="h-28 rounded-lg object-cover ring-1 ring-slate-200"
                      />
                    </a>
                  )}
                  <pre className="mt-1 max-h-32 overflow-auto rounded-lg bg-slate-50 p-2 text-[11px] text-slate-500">
                    {r.payload}
                  </pre>
                </div>
                <div className="flex gap-2">
                  <button
                    disabled={busyId === r.id}
                    onClick={() => decideReview(r.id, "approved")}
                    className="btn-primary text-xs"
                  >
                    تأیید
                  </button>
                  <button
                    disabled={busyId === r.id}
                    onClick={() => decideReview(r.id, "rejected")}
                    className="btn-ghost text-xs text-rose-600"
                  >
                    رد
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
