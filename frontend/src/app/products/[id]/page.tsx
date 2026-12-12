"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import type { Discount, PriceHistoryPoint, PriceRecord, Product, Store } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { formatDate, formatPrice, formatDateTime, toFa } from "@/lib/format";
import DiscountCard from "@/components/DiscountCard";
import FavoriteButton from "@/components/FavoriteButton";
import { ErrorState, Loading } from "@/components/States";

export default function ProductDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [product, setProduct] = useState<Product | null>(null);
  const [prices, setPrices] = useState<PriceRecord[]>([]);
  const [history, setHistory] = useState<PriceHistoryPoint[]>([]);
  const [discounts, setDiscounts] = useState<Discount[]>([]);
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const storeMap = new Map(stores.map((s) => [s.id, s]));

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [p, pr, hist, disc, storeList] = await Promise.all([
        apiGet<Product>(`/products/${id}`),
        apiGet<PriceRecord[]>(`/products/${id}/prices`),
        apiGet<PriceHistoryPoint[]>(`/products/${id}/price-history`),
        apiGet<Discount[]>("/discounts", { product_id: id, status: "active" }),
        apiGet<Store[]>("/stores"),
      ]);
      setProduct(p);
      setPrices(pr);
      setHistory(hist);
      setDiscounts(disc);
      setStores(storeList);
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

  const sortedPrices = [...prices].sort((a, b) => a.price - b.price);
  const minPrice = sortedPrices[0]?.price;
  const maxHistoryPrice = Math.max(...history.map((h) => h.price), 1);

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
      </div>

      <section>
        <div className="section-title">
          <h2>قیمت در فروشگاه‌های مختلف (مقایسه)</h2>
        </div>
        {sortedPrices.length === 0 ? (
          <div className="card p-6 text-center text-sm text-slate-500">
            هنوز قیمتی برای این محصول ثبت نشده است
          </div>
        ) : (
          <div className="card divide-y divide-slate-100">
            {sortedPrices.map((p) => (
              <div key={p.id} className="flex items-center justify-between gap-3 p-4">
                <div>
                  {(() => {
                    const store = storeMap.get(p.store_id);
                    return store ? (
                      <Link
                        href={`/stores/${store.slug}`}
                        className="text-sm font-extrabold text-slate-800 hover:text-teal-700"
                      >
                        {store.name}
                      </Link>
                    ) : (
                      <span className="text-sm font-extrabold text-slate-800">
                        فروشگاه {toFa(p.store_id)}
                      </span>
                    );
                  })()}
                  <p className="text-[11px] text-slate-400">
                    ثبت: {formatDateTime(p.recorded_at)}
                    {p.verification === "unverified" && " · تأییدنشده"}
                  </p>
                </div>
                <div className="text-end">
                  <p
                    className={`text-base font-black ${p.price === minPrice ? "text-teal-700" : "text-slate-800"}`}
                  >
                    {formatPrice(p.price)}
                  </p>
                  {p.price === minPrice && sortedPrices.length > 1 && (
                    <span className="badge bg-teal-50 text-teal-700">ارزان‌ترین</span>
                  )}
                  {p.previous_price && p.previous_price > p.price && (
                    <p className="text-[11px] text-slate-400 line-through">
                      {formatPrice(p.previous_price)}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section>
        <div className="section-title">
          <h2>تاریخچه تغییرات قیمت</h2>
        </div>
        {history.length === 0 ? (
          <div className="card p-6 text-center text-sm text-slate-500">داده‌ای برای نمودار موجود نیست</div>
        ) : (
          <div className="card p-4">
            <div className="flex h-40 items-end gap-1.5">
              {history.slice(-30).map((h, i) => (
                <div
                  key={i}
                  className="group relative flex-1 rounded-t bg-teal-600/80 hover:bg-teal-700"
                  style={{ height: `${Math.max(8, (h.price / maxHistoryPrice) * 100)}%` }}
                  title={`${h.store_name}: ${formatPrice(h.price)}`}
                />
              ))}
            </div>
            <div className="mt-2 flex justify-between text-[11px] text-slate-400">
              <span>{formatDate(history[0].recorded_at)}</span>
              <span>{formatDate(history[history.length - 1].recorded_at)}</span>
            </div>
            <div className="mt-3 flex flex-wrap gap-3 text-[11px] text-slate-500">
              {[...new Set(history.map((h) => h.store_name))].map((name) => (
                <span key={name} className="flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-full bg-teal-600" />
                  {name}
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      <section>
        <div className="section-title">
          <h2>تخفیف‌های فعال این محصول</h2>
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
    </div>
  );
}
