import Link from "next/link";

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-6 text-center text-xs text-slate-500 sm:px-6">
        <p className="font-bold text-slate-700">شکار تخفیف ساری — Shekar Discount</p>
        <p className="mt-1">
          مرجع مقایسه تخفیف فروشگاه‌های ساری | داده‌های نمایش‌داده‌شده در حالت توسعه آزمایشی و برچسب‌دار هستند
        </p>
        <div className="mt-2 flex justify-center gap-4">
          <Link href="/products" className="hover:text-teal-700">
            محصولات
          </Link>
          <Link href="/stores" className="hover:text-teal-700">
            فروشگاه‌ها
          </Link>
          <Link href="/install" className="hover:text-teal-700">
            نصب برنامه
          </Link>
        </div>
      </div>
    </footer>
  );
}
