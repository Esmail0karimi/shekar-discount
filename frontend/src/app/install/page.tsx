import Link from "next/link";

export const metadata = { title: "نصب برنامه | شکار تخفیف ساری" };

export default function InstallPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="rounded-3xl bg-teal-700 p-6 text-white">
        <h1 className="text-xl font-black">نصب «شکار تخفیف» روی گوشی</h1>
        <p className="mt-2 text-sm text-teal-50">
          نیازی به APK، مارکت یا دانلود فایل نصبی نیست؛ فقط از مرورگر گوشی نصب می‌شود و آیکون آن روی صفحه اصلی
          قرار می‌گیرد.
        </p>
      </div>

      <section className="card p-5">
        <h2 className="text-sm font-black text-slate-800">۱. نصب خودکار (پیشنهادی)</h2>
        <p className="mt-2 text-sm leading-7 text-slate-600">
          اگر مرورگر شما پشتیبانی کند، هنگام ورود به سایت یک پیام «نصب» در پایین صفحه نمایش داده می‌شود. کافی است
          روی دکمه <b>نصب</b> بزنید. اگر این پیام را ندیدید، راهنمای دستی زیر را دنبال کنید.
        </p>
      </section>

      <section className="card p-5">
        <h2 className="text-sm font-black text-slate-800">۲. نصب دستی در Chrome و مرورگرهای اندرویدی</h2>
        <ol className="mt-2 space-y-2 text-sm leading-7 text-slate-600 list-decimal ps-5">
          <li>آدرس سایت را در مرورگر باز کنید.</li>
          <li>روی منوی سه‌نقطه (بالای مرورگر) بزنید.</li>
          <li>گزینه «Add to Home screen» یا «نصب در صفحه اصلی» را انتخاب کنید.</li>
          <li>در پنجره باز‌شده «Install» یا «نصب» را بزنید.</li>
        </ol>
      </section>

      <section className="card p-5">
        <h2 className="text-sm font-black text-slate-800">۳. نصب در Safari (آیفون)</h2>
        <ol className="mt-2 space-y-2 text-sm leading-7 text-slate-600 list-decimal ps-5">
          <li>سایت را در Safari باز کنید.</li>
          <li>دکمه اشتراک‌گذاری (مربع با فلش) را بزنید.</li>
          <li>«Add to Home Screen» را انتخاب و «Add» را بزنید.</li>
        </ol>
      </section>

      <section className="card p-5">
        <h2 className="text-sm font-black text-slate-800">مزایای نصب</h2>
        <ul className="mt-2 space-y-1.5 text-sm text-slate-600 list-disc ps-5">
          <li>اجرای مستقل از مرورگر (Standalone Mode)</li>
          <li>آیکون اختصاصی روی صفحه اصلی</li>
          <li>نمایش صفحات دیده‌شده در حالت آفلاین</li>
          <li>سرعت بیشتر بارگذاری با کش هوشمند</li>
        </ul>
      </section>

      <Link href="/" className="inline-block text-sm font-bold text-teal-700">
        ← بازگشت به صفحه اصلی
      </Link>
    </div>
  );
}
