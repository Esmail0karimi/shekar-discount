"use client";

import { useEffect, useState } from "react";

export default function OfflineBanner() {
  const [online, setOnline] = useState(true);

  useEffect(() => {
    setOnline(navigator.onLine);
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  if (online) return null;

  return (
    <div className="bg-amber-500 px-4 py-2 text-center text-xs font-bold text-amber-950">
      آفلاین هستید — آخرین داده‌های ذخیره‌شده نمایش داده می‌شود. برای به‌روزرسانی، اتصال اینترنت را بررسی کنید.
    </div>
  );
}
