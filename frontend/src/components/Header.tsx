"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

const navItems = [
  { href: "/", label: "خانه" },
  { href: "/products", label: "محصولات" },
  { href: "/stores", label: "فروشگاه‌ها" },
  { href: "/map", label: "نقشه" },
  { href: "/favorites", label: "علاقه‌مندی" },
];

export default function Header() {
  const router = useRouter();
  const [q, setQ] = useState("");

  function onSearch(e: FormEvent) {
    e.preventDefault();
    const query = q.trim();
    router.push(query ? `/products?q=${encodeURIComponent(query)}` : "/products");
  }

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
          <Link href="/admin" className="btn-primary ms-2">
            پنل مدیریت
          </Link>
        </nav>
      </div>
      <nav className="flex items-center justify-around border-t border-slate-100 px-2 py-1.5 sm:hidden">
        {navItems.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="rounded-lg px-3 py-1.5 text-xs font-bold text-slate-600 hover:bg-slate-100"
          >
            {item.label}
          </Link>
        ))}
        <Link href="/admin" className="rounded-lg px-3 py-1.5 text-xs font-bold text-teal-700 hover:bg-teal-50">
          مدیریت
        </Link>
      </nav>
    </header>
  );
}
