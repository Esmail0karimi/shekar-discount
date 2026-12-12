"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, FormEvent, useState } from "react";
import { loginUser } from "@/lib/auth";
import { syncLocalFavorites } from "@/lib/favorites";
import { DEMO_MODE } from "@/lib/demo";

function LoginContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = searchParams.get("next") || "/";
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (DEMO_MODE) {
    return (
      <div className="card mx-auto mt-8 max-w-sm p-6 text-center">
        <h1 className="text-lg font-black text-slate-800">ورود در نسخه دمو غیرفعال است</h1>
        <p className="mt-2 text-xs leading-6 text-slate-500">
          نسخه GitHub Pages فقط مشاهده عمومی با داده آزمایشی را پشتیبانی می‌کند. حساب کاربری و
          علاقه‌مندی همگام به Backend واقعی نیاز دارد.
        </p>
      </div>
    );
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await loginUser(username, password);
      // همگام‌سازی علاقه‌مندی‌های محلی این دستگاه با حساب
      await syncLocalFavorites().catch(() => null);
      router.push(next);
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "خطا در ورود");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="card mx-auto mt-8 max-w-sm space-y-3 p-6">
      <h1 className="text-lg font-black text-slate-800">ورود به حساب کاربری</h1>
      <p className="text-xs text-slate-400">
        برای ذخیره علاقه‌مندی‌ها روی حساب و دریافت اعلان تخفیف‌ها وارد شوید.
      </p>
      <input
        className="input"
        placeholder="نام کاربری"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        autoComplete="username"
        required
      />
      <input
        className="input"
        type="password"
        placeholder="رمز عبور"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoComplete="current-password"
        required
      />
      {error && <p className="text-xs font-bold text-rose-600">{error}</p>}
      <button className="btn-primary w-full" disabled={busy}>
        {busy ? "در حال ورود..." : "ورود"}
      </button>
      <p className="text-center text-xs text-slate-500">
        حساب ندارید؟{" "}
        <Link href="/register" className="font-bold text-teal-700">
          ثبت‌نام
        </Link>
      </p>
    </form>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginContent />
    </Suspense>
  );
}
