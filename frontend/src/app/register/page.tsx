"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { loginUser, registerUser } from "@/lib/auth";
import { syncLocalFavorites } from "@/lib/favorites";
import { DEMO_MODE } from "@/lib/demo";

export default function RegisterPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (DEMO_MODE) {
    return (
      <div className="card mx-auto mt-8 max-w-sm p-6 text-center">
        <h1 className="text-lg font-black text-slate-800">ثبت‌نام در نسخه دمو غیرفعال است</h1>
        <p className="mt-2 text-xs leading-6 text-slate-500">
          این نسخه روی GitHub Pages فقط برای مشاهده عمومی ساخته شده است.
        </p>
      </div>
    );
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await registerUser(username, password, fullName);
      // ورود خودکار پس از ثبت‌نام
      await loginUser(username, password);
      await syncLocalFavorites().catch(() => null);
      router.push("/");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "خطا در ثبت‌نام");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="card mx-auto mt-8 max-w-sm space-y-3 p-6">
      <h1 className="text-lg font-black text-slate-800">ساخت حساب کاربری</h1>
      <p className="text-xs text-slate-400">
        با ثبت‌نام، علاقه‌مندی‌های شما روی همه دستگاه‌ها همگام و اعلان تخفیف‌های مورد علاقه‌تان فعال می‌شود.
      </p>
      <input
        className="input"
        placeholder="نام کاربری (انگلیسی، حداقل ۳ حرف)"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        autoComplete="username"
        required
        minLength={3}
        pattern="[a-zA-Z0-9_.-]+"
      />
      <input
        className="input"
        placeholder="نام و نام خانوادگی (اختیاری)"
        value={fullName}
        onChange={(e) => setFullName(e.target.value)}
      />
      <input
        className="input"
        type="password"
        placeholder="رمز عبور (حداقل ۸ کاراکتر)"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoComplete="new-password"
        required
        minLength={8}
      />
      {error && <p className="text-xs font-bold text-rose-600">{error}</p>}
      <button className="btn-primary w-full" disabled={busy}>
        {busy ? "در حال ساخت حساب..." : "ثبت‌نام"}
      </button>
      <p className="text-center text-xs text-slate-500">
        قبلاً ثبت‌نام کرده‌اید؟{" "}
        <Link href="/login" className="font-bold text-teal-700">
          ورود
        </Link>
      </p>
    </form>
  );
}
