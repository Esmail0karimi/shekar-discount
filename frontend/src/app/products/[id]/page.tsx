"use client";

import { use, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import type { Discount, PriceHistoryPoint, Product, Store } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { formatDate, formatPrice, formatDateTime, toFa } from "@/lib/format";
import DiscountCard from "@/components/DiscountCard";
import FavoriteButton from "@/components/FavoriteButton";
import { ErrorState, Loading } from "@/components/States";

interface PriceStats {
  min: number | null;
  max: number | null;
  avg: number | null;
  count: number;
  spread_percent: number | null;
  cheapest_store_id: number | null;
  cheapest_store_name: string | null;
}

interface CurrentPrice {
  store_id: number;
  store_name: string;
  branch_id?: number | null;
  price: number;
  previous_price?: number | null;
  recorded_at: string;
  verification: string;
  is_cheapest: boolean;
  diff_from_cheapest_percent: number | null;
}

interface Trend {
  direction: "up" | "down" | "flat" | "unknown";
  change_percent: number | null;
  points: number;
}

interface DiscountVerdict {
  discount_id: number;
  store_id: number;
  store_name: string;
  old_price?: number | null;
  new_price?: number | null;
  discount_percent?: number | null;
  verdict: "real" | "normal" | "advertising" | "unknown";
  verdict_label: string;
  reason: string;
  vs_history_avg_percent: number | null;
  end_date?: string | null;
}

interface Insights {
  product_id: number;
  history_days: number;
  history_points: number;
  stats: PriceStats;
  current_prices: CurrentPrice[];
  trend: Trend;
  discounts: DiscountVerdict[];
}

const SERIES_COLORS = ["#0f766e", "#e11d48", "#2563eb", "#d97706", "#7c3aed", "#0891b2"];

const VERDICT_STYLE: Record<string, string> = {
  real: "bg-teal-50 text-teal-700",
  advertising: "bg-rose-50 text-rose-700",
  normal: "bg-amber-50 text-amber-700",
  unknown: "bg-slate-100 text-slate-500",
};

const TREND_LABEL: Record<string, { text: string; cls: string; arrow: string }> = {
  down: { text: "روند نزولی قیمت", cls: "text-teal-700", arrow: "▼" },
  up: { text: "روند صعودی قیمت", cls: "text-rose-600", arrow: "▲" },
  flat: { text: "قیمت ثابت", cls: "text-slate-500", arrow: "→" },
  unknown: { text: "روند نامشخص", cls: "text-slate-400", arrow: "·" },
};

function PriceChart({ history }: { history: PriceHistoryPoint[] }) {
  const { series, min, max, firstDate, lastDate } = useMemo(() => {
    const byStore = new Map<string, PriceHistoryPoint[]>();
    history.forEach((h) => {
      const list = byStore.get(h.store_name) || [];
      list.push(h);
      byStore.set(h.store_name, list);
    });
    const prices = history.map((h) => h.price);
    const times = history.map((h) => new Date(h.recorded_at).getTime());
    return {
      series: [...byStore.entries()].map(([name, points]) => ({
        name,
        points: points.sort(
          (a, b) => new Date(a.recorded_at).getTime() - new Date(b.recorded_at).getTime()
        ),
      })),
      min: Math.min(...prices),
      max: Math.max(...prices),
      firstDate: new Date(Math.min(...times)),
      lastDate: new Date(Math.max(...times)),
    };
  }, [history]);

  const W = 640;
  const H = 240;
  const PAD = { top: 16, bottom: 28, start: 52, end: 12 };
  const range = max - min || 1;
  const allTimes = history.map((h) => new Date(h.recorded_at).getTime());
  const tMin = Math.min(...allTimes);
  const tMax = Math.max(...allTimes);
  const tRange = tMax - tMin || 1;

  const x = (t: number) => PAD.start + ((t - tMin) / tRange) * (W - PAD.start - PAD.end);
  const y = (p: number) => PAD.top + (1 - (p - min) / range) * (H - PAD.top - PAD.bottom);

  const yTicks = [min, min + range / 2, max];

  return (
    <div className="card p-4">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="نمودار تغییرات قیمت">
        {yTicks.map((tick, i) => (
          <g key={i}>
            <line
              x1={PAD.start}
              x2={W - PAD.end}
              y1={y(tick)}
              y2={y(tick)}
              stroke="#e2e8f0"
              strokeDasharray="4 4"
            />
            <text x={PAD.start - 6} y={y(tick) + 4} fontSize="10" fill="#94a3b8" textAnchor="end">
              {toFa(Math.round(tick).toLocaleString("en-US"))}
            </text>
          </g>
        ))}
        {series.map((s, i) => {
          const color = SERIES_COLORS[i % SERIES_COLORS.length];
          const d = s.points
            .map(
              (p, idx) =>
                `${idx === 0 ? "M" : "L"}${x(new Date(p.recorded_at).getTime()).toFixed(1)},${y(p.price).toFixed(1)}`
            )
            .join(" ");
          return (
            <g key={s.name}>
              <path d={d} fill="none" stroke={color} strokeWidth="2" />
              {s.points.length <= 40 &&
                s.points.map((p, idx) => (
                  <circle
                    key={idx}
                    cx={x(new Date(p.recorded_at).getTime())}
                    cy={y(p.price)}
                    r="2.5"
                    fill={color}
                  >
                    <title>{`${s.name} — ${formatPrice(p.price)} — ${formatDate(p.recorded_at)}`}</title>
                  </circle>
                ))}
            </g>
          );
        })}
        <text x={PAD.start} y={H - 8} fontSize="10" fill="#94a3b8">
          {formatDate(firstDate.toISOString())}
        </text>
        <text x={W - PAD.end} y={H - 8} fontSize="10" fill="#94a3b8" textAnchor="end">
          {formatDate(lastDate.toISOString())}
        </text>
      </svg>
      <div className="mt-2 flex flex-wrap gap-3 text-[11px] text-slate-600">
        {series.map((s, i) => (
          <span key={s.name} className="flex items-center gap-1.5">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ background: SERIES_COLORS[i % SERIES_COLORS.length] }}
            />
            {s.name}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function ProductDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [product, setProduct] = useState<Product | null>(null);
  const [history, setHistory] = useState<PriceHistoryPoint[]>([]);
  const [discounts, setDiscounts] = useState<Discount[]>([]);
  const [insights, setInsights] = useState<Insights | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [p, hist, disc, ins] = await Promise.all([
        apiGet<Product>(`/products/${id}`),
        apiGet<PriceHistoryPoint[]>(`/products/${id}/price-history`),
        apiGet<Discount[]>("/discounts", { product_id: id, status: "active" }),
        apiGet<Insights>(`/products/${id}/insights`).catch(() => null),
      ]);
      setProduct(p);
      setHistory(hist);
      setDiscounts(disc);
      setInsights(ins);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!product) return null;

  const stats = insights?.stats;
  const trend = insights?.trend;
  const trendInfo = trend ? TREND_LABEL[trend.direction] : null;
  const verdicts = insights?.discounts || [];

  return (
    <div className="space-y-6">
      <div className="card p-5">
        <div className="flex flex-wrap items-start gap-4">
          <div className="flex h-24 w-24 items-center justify-center rounded-2xl bg-slate-100 text-4xl">
            {product.image_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={product.image_url} alt={product.name} className="h-24 w-24 rounded-2xl object-cover" />
            ) : (
              <span aria-hidden>📦</span>
            )}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <h1 className="text-xl font-black text-slate-800">{product.name}</h1>
              <FavoriteButton kind="product" id={product.id} label={product.name} />
            </div>
            <p className="mt-1 text-sm text-slate-500">
              {product.brand && <span className="font-bold">{product.brand}</span>}
              {product.weight ? ` · وزن: ${toFa(product.weight)} ${product.unit || ""}` : ""}
              {product.volume ? ` · حجم: ${toFa(product.volume)} ${product.unit || ""}` : ""}
              {product.barcode ? ` · بارکد: ${toFa(product.barcode)}` : ""}
            </p>
            {product.description && (
              <p className="mt-2 text-sm text-slate-600">{product.description}</p>
            )}
          </div>
        </div>

        {stats && stats.count > 0 && (
          <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-5">
            <div className="rounded-xl bg-teal-50 p-3 text-center">
              <p className="text-sm font-black text-teal-700">{formatPrice(stats.min)}</p>
              <p className="text-[11px] text-teal-600">ارزان‌ترین</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 text-center">
              <p className="text-sm font-black text-slate-700">{formatPrice(stats.max)}</p>
              <p className="text-[11px] text-slate-500">گران‌ترین</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 text-center">
              <p className="text-sm font-black text-slate-700">{formatPrice(stats.avg)}</p>
              <p className="text-[11px] text-slate-500">میانگین بازار</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-3 text-center">
              <p className="text-sm font-black text-slate-700">
                {stats.spread_percent != null ? `${toFa(stats.spread_percent)}٪` : "—"}
              </p>
              <p className="text-[11px] text-slate-500">اختلاف قیمت</p>
            </div>
            {trendInfo && (
              <div className="rounded-xl bg-slate-50 p-3 text-center">
                <p className={`text-sm font-black ${trendInfo.cls}`}>
                  {trendInfo.arrow} {trendInfo.text}
                </p>
                <p className="text-[11px] text-slate-500">
                  {trend?.change_percent != null ? `${toFa(trend.change_percent)}٪` : ""}
                  {insights ? ` · ${toFa(insights.history_days)} روز تاریخچه` : ""}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      <section>
        <div className="section-title">
          <h2>قیمت در فروشگاه‌های مختلف (مقایسه)</h2>
          {stats?.cheapest_store_name && (
            <span className="text-xs font-bold text-teal-700">
              ارزان‌ترین: {stats.cheapest_store_name}
            </span>
          )}
        </div>
        {!insights || insights.current_prices.length === 0 ? (
          <div className="card p-6 text-center text-sm text-slate-500">
            هنوز قیمتی برای این محصول ثبت نشده است
          </div>
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[560px] text-right text-xs">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="p-3 font-bold">فروشگاه</th>
                  <th className="p-3 font-bold">قیمت</th>
                  <th className="p-3 font-bold">اختلاف با ارزان‌ترین</th>
                  <th className="p-3 font-bold">آخرین ثبت</th>
                  <th className="p-3 font-bold">وضعیت</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {insights.current_prices.map((p) => (
                  <tr key={`${p.store_id}-${p.branch_id ?? 0}`}>
                    <td className="p-3 font-extrabold text-slate-800">{p.store_name}</td>
                    <td
                      className={`p-3 font-black ${p.is_cheapest ? "text-teal-700" : "text-slate-800"}`}
                    >
                      {formatPrice(p.price)}
                    </td>
                    <td className="p-3 text-slate-500">
                      {p.is_cheapest
                        ? "—"
                        : p.diff_from_cheapest_percent != null
                          ? `${toFa(p.diff_from_cheapest_percent)}٪ گران‌تر`
                          : "—"}
                    </td>
                    <td className="p-3 text-slate-400">{formatDateTime(p.recorded_at)}</td>
                    <td className="p-3">
                      {p.is_cheapest ? (
                        <span className="badge bg-teal-50 text-teal-700">ارزان‌ترین</span>
                      ) : p.verification === "unverified" ? (
                        <span className="badge bg-amber-50 text-amber-700">تأییدنشده</span>
                      ) : (
                        <span className="badge bg-slate-100 text-slate-500">معتبر</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section>
        <div className="section-title">
          <h2>تاریخچه تغییرات قیمت</h2>
          {insights && (
            <span className="text-[11px] text-slate-400">
              {toFa(insights.history_points)} رکورد در {toFa(insights.history_days)} روز
            </span>
          )}
        </div>
        {history.length < 2 ? (
          <div className="card p-6 text-center text-sm text-slate-500">
            برای نمودار به حداقل ۲ رکورد قیمت نیاز است
          </div>
        ) : (
          <PriceChart history={history} />
        )}
      </section>

      <section>
        <div className="section-title">
          <h2>تحلیل تخفیف‌های فعال (واقعی یا تبلیغاتی؟)</h2>
        </div>
        {verdicts.length === 0 ? (
          <div className="card p-6 text-center text-sm text-slate-500">
            تخفیف فعالی برای تحلیل وجود ندارد
          </div>
        ) : (
          <div className="space-y-2">
            {verdicts.map((v) => (
              <div key={v.discount_id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
                <div className="min-w-0">
                  <p className="text-sm font-extrabold text-slate-800">
                    {v.store_name}
                    <span className={`badge ms-2 ${VERDICT_STYLE[v.verdict]}`}>{v.verdict_label}</span>
                  </p>
                  <p className="mt-1 text-xs text-slate-500">{v.reason}</p>
                  <p className="mt-0.5 text-[11px] text-slate-400">
                    {v.old_price ? `${formatPrice(v.old_price)} ← ` : ""}
                    <b className="text-rose-600">{formatPrice(v.new_price)}</b>
                    {v.vs_history_avg_percent != null && (
                      <>
                        {" · "}
                        {v.vs_history_avg_percent < 0
                          ? `${toFa(Math.abs(v.vs_history_avg_percent))}٪ زیر میانگین تاریخی`
                          : v.vs_history_avg_percent > 0
                            ? `${toFa(v.vs_history_avg_percent)}٪ بالای میانگین تاریخی`
                            : "هم‌تراز میانگین تاریخی"}
                      </>
                    )}
                    {v.end_date ? ` · پایان: ${formatDate(v.end_date)}` : ""}
                  </p>
                </div>
              </div>
            ))}
            <p className="text-[11px] text-slate-400">
              داوری بر اساس تاریخچه قیمت همین محصول در سامانه انجام می‌شود؛ هرچه داده بیشتر باشد، دقیق‌تر است.
            </p>
          </div>
        )}
      </section>

      {discounts.length > 0 && (
        <section>
          <div className="section-title">
            <h2>کارت تخفیف‌های فعال</h2>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {discounts.map((d) => (
              <DiscountCard key={d.id} discount={d} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
