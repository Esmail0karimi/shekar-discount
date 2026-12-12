"use client";

import { useEffect } from "react";

/**
 * ثبت Service Worker در همه حالت‌ها (سروری و GitHub Pages).
 * مسیر با در نظر گرفتن basePath ساخته می‌شود.
 */
export default function SWRegister() {
  useEffect(() => {
    if (process.env.NODE_ENV === "development") return;
    if (!("serviceWorker" in navigator)) return;
    const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";
    navigator.serviceWorker.register(`${basePath}/sw.js`).catch(() => {
      /* ثبت شکست خورده اثری روی کاربر ندارد */
    });
  }, []);
  return null;
}
