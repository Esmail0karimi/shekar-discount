"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { Discount, Product } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { getUserToken } from "@/lib/auth";
import { FavoriteEntry, fetchServerFavorites, getFavorites, subscribeFavorites } from "@/lib/favorites";
import { formatPrice, toFa } from "@/lib/format";
import FavoriteButton from "@/components/FavoriteButton";
import DiscountCard from "@/components/DiscountCard";
import { EmptyState } from "@/components/States";

export default function FavoritesPage() {
  const [items, setItems] = useState<FavoriteEntry[]>([]);
  const [products, setProducts] = useState<Record<number, Product | null>>({});
  const [discounts, setDiscounts] = useState<Record<number, Discount | null>>({});
  const [loggedIn, setLoggedIn] = useState(false);

  useEffect(() => {
    setLoggedIn(Boolean(getUserToken()));
    async function load() {
      if (getUserToken()) {
        // همگام‌سازی داده محلی این دستگاه با حساب، سپس دریافت فهرست سرور
        const { syncLocalFavorites } = await import("@/lib/favorites");
        await syncLocalFavorites();
        const server = await fetchServerFavorites();
        if (server.length) {
          setItems(server);
          return;
        }
      }
      setItems(getFavorites());
    }
    load();
    return subscribeFavorites(setItems);
  }, []);

  useEffect(() => {
    const productIds = items.filter((i) => i.kind === "product").map((i) => i.id);
    const discountIds = items.filter((i) => i.kind === "discount").map((i) => i.id);
    const keys = items.map((i) => i.key).join(",");

    Promise.all(
      productIds.map((id) =>
        apiGet<Product>(`/products/${id}`).catch(() => null).then((p) => [id, p] as const)
      )
    ).then((pairs) => setProducts(Object.fromEntries(pairs)));

    Promise.all(
      discountIds.map((id) =>
        apiGet<Discount>(`/discounts/${id}`).catch(() => null).then((d) => [id, d] as const)
      )
    ).then((pairs) => setDiscounts(Object.fromEntries(pairs)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [items.map((i) => i.key).join(",")]);

  const productEntries = items.filter((i) => i.kind === "product");
  const discountEntries = items.filter((i) => i.kind === "discount");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-black text-slate-800">علاقه‌مندی‌های من</h1>
        <p className="text-xs text-slate-400">
          {toFa(items.length)} مورد ذخیره‌شده روی همین دستگاه (بدون نیاز به حساب کاربری)
        </p>
      </div>

      {items.length === 0 && (
        <EmptyState
          title="هنوز محصول یا تخفیفی را به علاقه‌مندی‌ها اضافه نکرده‌اید"
          hint="روی آیکون ♡ کارت‌ها بزنید تا اینجا ذخیره شود"
        />
      )}

      {productEntries.length > 0 && (
        <section>
          <div className="section-title">
            <h2>محصولات</h2>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {productEntries.map((entry) => {
              const p = products[entry.id];
              return (
                <div key={entry.key} className="card flex items-center justify-between gap-2 p-3">
                  <div className="min-w-0">
                    {p ? (
                      <Link href={`/products/${p.id}`} className="text-sm font-extrabold text-slate-800 hover:text-teal-700">
                        {p.name}
                      </Link>
                    ) : (
                      <p className="text-sm font-extrabold text-slate-400">{entry.label} (حذف شده)</p>
                    )}
                    <p className="text-[11px] text-slate-400">{p?.brand || "—"}</p>
                  </div>
                  <FavoriteButton kind="product" id={entry.id} label={entry.label} />
                </div>
              );
            })}
          </div>
        </section>
      )}

      {discountEntries.length > 0 && (
        <section>
          <div className="section-title">
            <h2>تخفیف‌ها</h2>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {discountEntries.map((entry) => {
              const d = discounts[entry.id];
              if (!d) {
                return (
                  <div key={entry.key} className="card p-4 text-center text-xs text-slate-400">
                    {entry.label}
                    <div className="mt-2">
                      <FavoriteButton kind="discount" id={entry.id} label={entry.label} />
                    </div>
                  </div>
                );
              }
              return (
                <div key={entry.key} className="relative">
                  <DiscountCard discount={d} />
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
