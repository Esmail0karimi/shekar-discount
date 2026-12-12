"use client";

import { useEffect, useState } from "react";
import { API_URL } from "@/lib/api";
import { getUserToken } from "@/lib/auth";
import { DEMO_MODE } from "@/lib/demo";

function urlBase64ToUint8Array(base64String: string): Uint8Array<ArrayBuffer> {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(base64);
  const buffer = new ArrayBuffer(raw.length);
  const output = new Uint8Array(buffer);
  for (let i = 0; i < raw.length; i++) output[i] = raw.charCodeAt(i);
  return output;
}

type State = "unsupported" | "loading" | "off" | "on" | "error";

export default function NotifyButton({ className = "" }: { className?: string }) {
  const [state, setState] = useState<State>("loading");
  const [message, setMessage] = useState("");

  const supported =
    typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window;

  useEffect(() => {
    if (!supported) {
      setState("unsupported");
      return;
    }
    navigator.serviceWorker.ready
      .then((reg) => reg.pushManager.getSubscription())
      .then((sub) => setState(sub ? "on" : "off"))
      .catch(() => setState("off"));
  }, [supported]);

  async function enable() {
    if (!getUserToken()) {
      setMessage("برای فعال‌سازی اعلان ابتدا وارد حساب شوید");
      return;
    }
    setState("loading");
    try {
      // مجوز صریح از کاربر — بدون درخواست قبلی هیچ اعلانی ارسال نمی‌شود
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        setState("off");
        setMessage("مجوز اعلان داده نشد");
        return;
      }
      const keyRes = await fetch(`${API_URL}/api/v1/push/public-key`);
      const { public_key } = await keyRes.json();
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(public_key),
      });
      const res = await fetch(`${API_URL}/api/v1/push/subscribe`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${getUserToken()}`,
        },
        body: JSON.stringify(sub.toJSON()),
      });
      if (!res.ok) throw new Error("ثبت اشتراک ناموفق بود");
      setState("on");
      setMessage("اعلان فعال شد");
    } catch (e) {
      setState("error");
      setMessage(e instanceof Error ? e.message : "خطا در فعال‌سازی");
    }
  }

  async function disable() {
    try {
      const reg = await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.getSubscription();
      if (sub) {
        await fetch(`${API_URL}/api/v1/push/unsubscribe`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${getUserToken()}`,
          },
          body: JSON.stringify({ endpoint: sub.endpoint }),
        });
        await sub.unsubscribe();
      }
      setState("off");
      setMessage("اعلان غیرفعال شد");
    } catch {
      setState("on");
    }
  }

  if (DEMO_MODE) {
    return (
      <span className={`text-[11px] text-white/70 ${className}`}>
        اعلان‌ها در نسخه دمو GitHub Pages غیرفعال است
      </span>
    );
  }

  if (state === "unsupported") {
    return (
      <span className={`text-[11px] text-slate-400 ${className}`}>
        مرورگر شما از اعلان وب پشتیبانی نمی‌کند
      </span>
    );
  }

  return (
    <div className={`flex flex-col gap-1 ${className}`}>
      <button
        onClick={state === "on" ? disable : enable}
        disabled={state === "loading"}
        className={state === "on" ? "btn-ghost text-xs text-rose-600" : "btn-primary text-xs"}
      >
        {state === "loading"
          ? "در حال پردازش..."
          : state === "on"
            ? "🔔 اعلان فعال است — غیرفعال کن"
            : "🔔 فعال‌سازی اعلان تخفیف‌ها"}
      </button>
      {message && <span className="text-[10px] text-slate-400">{message}</span>}
    </div>
  );
}
