import Link from "next/link";

export const metadata = { title: "آفلاین | شکار تخفیف ساری" };

export default function OfflinePage() {
  return (
    <div className="card mx-auto mt-10 max-w-md p-10 text-center">
      <div className="text-5xl">📡</div>
      <h1 className="mt-3 text-lg font-black text-slate-800">اتصال اینترنت برقرار نیست</h1>
      <p className="mt-2 text-sm leading-7 text-slate-500">
        در حال حاضر آفلاین هستید. صفحات بازدیدشده قبلی با داده‌های ذخیره‌شده نمایش داده می‌شوند. برای دریافت
        قیمت‌های تازه، اتصال خود را بررسی کنید.
      </p>
      <Link href="/" className="btn-primary mt-4">
        تلاش دوباره
      </Link>
    </div>
  );
}
