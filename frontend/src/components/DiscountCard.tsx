import Link from "next/link";
import type { Discount } from "@/lib/types";
import { daysLeft, formatDate, formatPrice, toFa } from "@/lib/format";
import FavoriteButton from "@/components/FavoriteButton";

export default function DiscountCard({ discount }: { discount: Discount }) {
  const percent = discount.computed_percent ?? discount.discount_percent ?? 0;
  const left = daysLeft(discount.end_date);

  return (
    <article className="card flex flex-col overflow-hidden">
      <div className="relative flex h-28 items-center justify-center bg-gradient-to-br from-teal-50 to-slate-100 text-4xl">
        <span aria-hidden>🛒</span>
        {percent !== null && percent > 0 && (
          <span className="badge absolute start-3 top-3 bg-rose-600 text-white">
            {toFa(Math.round(percent))}٪ تخفیف
          </span>
        )}
        {discount.verification === "unverified" && (
          <span className="badge absolute end-3 top-3 bg-amber-100 text-amber-800">تأییدنشده</span>
        )}
        {discount.product_id ? (
          <FavoriteButton
            kind="product"
            id={discount.product_id}
            label={discount.product_name || discount.name}
            className="absolute bottom-3 end-3"
          />
        ) : (
          <FavoriteButton
            kind="discount"
            id={discount.id}
            label={discount.name}
            className="absolute bottom-3 end-3"
          />
        )}
      </div>
      <div className="flex flex-1 flex-col p-3">
        <h3 className="line-clamp-2 text-sm font-extrabold text-slate-800">
          {discount.product_id ? (
            <Link href={`/products/${discount.product_id}`} className="hover:text-teal-700">
              {discount.product_name || discount.name}
            </Link>
          ) : (
            discount.name
          )}
        </h3>
        <p className="mt-0.5 text-xs text-slate-500">
          {discount.product_brand && <span>{discount.product_brand} · </span>}
          {discount.store_name}
          {discount.branch_name ? ` — ${discount.branch_name}` : ""}
        </p>

        <div className="mt-3 flex items-end justify-between gap-2">
          <div>
            {discount.old_price !== null && discount.old_price !== undefined && (
              <p className="text-xs text-slate-400 line-through">
                {formatPrice(discount.old_price, discount.currency)}
              </p>
            )}
            <p className="text-base font-black text-rose-600">
              {formatPrice(discount.new_price, discount.currency)}
            </p>
          </div>
          <div className="text-end">
            {left !== null && (
              <p className={`text-[11px] font-bold ${left <= 2 ? "text-rose-600" : "text-slate-400"}`}>
                {left <= 0 ? "منقضی" : `${toFa(left)} روز تا پایان`}
              </p>
            )}
            <p className="text-[11px] text-slate-400">{formatDate(discount.end_date)}</p>
          </div>
        </div>
      </div>
    </article>
  );
}
