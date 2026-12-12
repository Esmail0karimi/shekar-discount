"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { clearAdminToken, getAdminToken } from "@/lib/admin";

const navItems = [
  { href: "/admin", label: "داشبورد" },
  { href: "/admin/stores", label: "فروشگاه‌ها" },
  { href: "/admin/products", label: "محصولات" },
  { href: "/admin/categories", label: "دسته‌بندی‌ها" },
  { href: "/admin/sources", label: "منابع اطلاعاتی" },
  { href: "/admin/ocr", label: "OCR تصاویر" },
  { href: "/admin/users", label: "کاربران" },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [authed, setAuthed] = useState(false);
  const isLoginPage = pathname === "/admin";

  useEffect(() => {
    const token = getAdminToken();
    setAuthed(Boolean(token));
    setReady(true);
    if (!token && !isLoginPage) {
      router.replace("/admin");
    }
  }, [pathname, isLoginPage, router]);

  if (!ready) {
    return <div className="py-16 text-center text-sm text-slate-400">در حال بررسی دسترسی...</div>;
  }

  if (!authed && !isLoginPage) return null;

  function logout() {
    clearAdminToken();
    router.replace("/admin");
  }

  return (
    <div className="space-y-4">
      {authed && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-white p-2 ring-1 ring-slate-200">
          <nav className="flex flex-wrap gap-1">
            {navItems.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`rounded-xl px-3 py-2 text-xs font-bold sm:text-sm ${
                    active ? "bg-teal-700 text-white" : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <button onClick={logout} className="btn-ghost text-xs">
            خروج
          </button>
        </div>
      )}
      {children}
    </div>
  );
}
