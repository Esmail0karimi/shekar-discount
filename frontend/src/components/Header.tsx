"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { clearUserToken, fetchMe, getUserToken, loginUser, type PublicUser } from "@/lib/auth";

export default function Header() {
  const router = useRouter();
  const [q, setQ] = useState("");
  const [user, setUser] = useState<PublicUser | null>(null);

  useEffect(() => {
    fetchMe().then(setUser);
    const onStorage = () => fetchMe().then(setUser);
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  function onSearch(e: FormEvent) {
    e.preventDefault();
    const query = q.trim();
    router.push(query ? `/products?q=${encodeURIComponent(query)}` : "/products");
  }

  function logout() {
    clearUserToken();
    setUser(null);
    router.refresh();
  }

  const navItems = [
    { href: "/", label: "خانه" },
    { href: "/products", label: "محصولات" },
    { href: "/stores", label: "فروشگاه‌ها" },
    { href: "/map", label: "نقشه" },
    { href: "/favorites", label: "علاقه‌مندی" },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3 sm:px-6">
        <Link href="/" className="flex shrink-0 items-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-700 text-lg font-black text-white">
            ش
          </span>
          <span className="hidden text-base font-extrabold text-slate-800 sm:block">
            شکار تخفیف ساری
          </span>
        </Link>

        <form onSubmit={onSearch} className="min-w-0 flex-1">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="جست‌وجوی محصول، برند یا فروشگاه..."
            className="input"
            aria-label="جست‌وجو"
          />
        </form>

        <nav className="hidden items-center gap-1 sm:flex">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-xl px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              {item.label}
            </Link>
          ))}
          {user ? (
            <span className="flex items-center gap-2 ms-2">
              <span className="rounded-xl bg-teal-50 px-3 py-2 text-xs font-bold text-teal-700">
                {user.full_name || user.username}
              </span>
              <button onClick={logout} className="btn-ghost px-3 py-2 text-xs">
                خروج
              </button>
            </span>
          ) : (
            <Link href="/login" className="btn-primary ms-2">
              ورود / ثبت‌نام
            </Link>
          )}
        </nav>
      </div>
      <nav className="flex items-center justify-around border-t border-slate-100 px-2 py-1.5 sm:hidden">
        {navItems.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="rounded-lg px-2 py-1.5 text-[11px] font-bold text-slate-600 hover:bg-slate-100"
          >
            {item.label}
          </Link>
        ))}
        <Link
          href={user ? "/favorites" : "/login"}
          className="rounded-lg px-2 py-1.5 text-[11px] font-bold text-teal-700 hover:bg-teal-50"
        >
          {user ? "حساب من" : "ورود"}
        </Link>
      </nav>
    </header>
  );
}
