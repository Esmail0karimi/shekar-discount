"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const DISMISS_KEY = "shekar-install-dismissed-at";
const DISMISS_DAYS = 7;

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

function isStandalone(): boolean {
  if (typeof window === "undefined") return false;
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: minimal-ui)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

function recentlyDismissed(): boolean {
  try {
    const at = localStorage.getItem(DISMISS_KEY);
    if (!at) return false;
    return Date.now() - Number(at) < DISMISS_DAYS * 86_400_000;
  } catch {
    return false;
  }
}

export default function InstallPrompt() {
  const [deferred, setDeferred] = useState<BeforeInstallPromptEvent | null>(null);
  const [visible, setVisible] = useState(false);
  const [installed, setInstalled] = useState(false);

  useEffect(() => {
    if (isStandalone() || recentlyDismissed()) {
      setInstalled(isStandalone());
      return;
    }
    const handler = (e: Event) => {
      e.preventDefault();
      setDeferred(e as BeforeInstallPromptEvent);
      setVisible(true);
    };
    window.addEventListener("beforeinstallprompt", handler);
    window.addEventListener("appinstalled", () => {
      setInstalled(true);
      setVisible(false);
    });
    // اگر رویداد نصب پشتیبانی نشود، پیام راهنمای دستی نمایش داده می‌شود
    const timer = setTimeout(() => {
      if (!isStandalone() && !recentlyDismissed()) setVisible(true);
    }, 2500);
    return () => {
      window.removeEventListener("beforeinstallprompt", handler);
      clearTimeout(timer);
    };
  }, []);

  function dismiss() {
    try {
      localStorage.setItem(DISMISS_KEY, String(Date.now()));
    } catch {
      /* ignore */
    }
    setVisible(false);
  }

  async function install() {
    if (!deferred) {
      window.location.href = "/install";
      return;
    }
    await deferred.prompt();
    const choice = await deferred.userChoice;
    if (choice.outcome === "accepted") setVisible(false);
    setDeferred(null);
  }

  if (!visible || installed) return null;

  return (
    <div className="fixed inset-x-0 bottom-0 z-50 p-3 sm:p-4">
      <div className="mx-auto flex max-w-6xl items-center gap-3 rounded-2xl bg-slate-900 p-4 text-white shadow-2xl">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-600 text-lg font-black">
          ش
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-bold">نصب «شکار تخفیف» روی صفحه اصلی گوشی</p>
          <p className="mt-0.5 text-xs text-slate-300">
            بدون نیاز به APK و مارکت — فقط با یک لمس به‌صورت برنامه جداگانه نصب می‌شود.
          </p>
        </div>
        <button onClick={install} className="btn-primary shrink-0 text-xs">
          نصب
        </button>
        <button
          onClick={dismiss}
          aria-label="بستن"
          className="shrink-0 rounded-lg p-2 text-slate-400 hover:bg-white/10 hover:text-white"
        >
          ✕
        </button>
      </div>
      <Link
        href="/install"
        className="mx-auto mt-1 block w-fit text-xs text-slate-500 underline hover:text-slate-700"
      >
        راهنمای نصب دستی
      </Link>
    </div>
  );
}
