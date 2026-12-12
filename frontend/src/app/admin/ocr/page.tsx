"use client";

import { useCallback, useEffect, useState } from "react";
import type { Store } from "@/lib/types";
import { API_URL, apiGet } from "@/lib/api";
import { getAdminToken } from "@/lib/admin";
import { formatPrice, toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

interface OcrExtracted {
  name?: string | null;
  old_price?: number | null;
  new_price?: number | null;
  discount_percent?: number | null;
  end_date?: string | null;
  confidence?: number;
  needs_review?: boolean;
}

interface OcrResult {
  status: string;
  message: string;
  image_url?: string | null;
  ocr_text: string;
  engine: string;
  engine_confidence: number;
  verification?: string | null;
  verification_reason?: string | null;
  product_matched: boolean;
  discount_id?: number | null;
  review_id?: number | null;
  reasons: string[];
  extracted?: OcrExtracted | null;
}

interface EngineStatus {
  active: string;
  engines: { name: string; label: string; available: boolean }[];
  max_upload_mb: number;
}

export default function AdminOcrPage() {
  const [status, setStatus] = useState<EngineStatus | null>(null);
  const [stores, setStores] = useState<Store[]>([]);
  const [storeId, setStoreId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<OcrResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [s, storeList] = await Promise.all([
        fetch(`${API_URL}/api/v1/ocr/status`, {
          headers: { Authorization: `Bearer ${getAdminToken()}` },
        }).then((r) => r.json()),
        apiGet<Store[]>("/stores"),
      ]);
      setStatus(s);
      setStores(storeList);
      if (storeList.length) setStoreId(String(storeList[0].id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت وضعیت");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const selected = e.target.files?.[0] || null;
    setFile(selected);
    setResult(null);
    if (selected) setPreview(URL.createObjectURL(selected));
    else setPreview(null);
  }

  async function run(mode: "preview" | "process") {
    if (!file) return;
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append("file", file);
      if (mode === "process") {
        if (!storeId) throw new Error("فروشگاه را انتخاب کنید");
        form.append("store_id", storeId);
      }
      const token = getAdminToken();
      const res = await fetch(`${API_URL}/api/v1/ocr/${mode}`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "خطا در پردازش تصویر");
      setResult(body as OcrResult);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطای ناشناخته");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <Loading />;
  if (error && !status) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-black text-slate-800">استخراج تخفیف از تصویر (OCR)</h1>
        <p className="text-xs text-slate-400">
          موتور فعال: <b>{status?.active}</b> ·{" "}
          {status?.engines.map((e) => `${e.label}: ${e.available ? "آماده" : "در دسترس نیست"}`).join(" · ")}
          {" "}· حداکثر حجم: {toFa(status?.max_upload_mb || 8)} مگابایت
        </p>
      </div>

      <div className="card grid grid-cols-1 gap-4 p-4 sm:grid-cols-2">
        <div>
          <label className="text-xs font-bold text-slate-500">
            تصویر پوستر/کاتالوگ/تراکت
            <input type="file" accept="image/png,image/jpeg,image/webp,image/gif" onChange={onFile} className="input mt-1" />
          </label>
          <label className="mt-3 block text-xs font-bold text-slate-500">
            فروشگاه (برای ثبت نهایی)
            <select className="input mt-1" value={storeId} onChange={(e) => setStoreId(e.target.value)}>
              <option value="">— انتخاب —</option>
              {stores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <div className="mt-3 flex gap-2">
            <button className="btn-ghost text-xs" disabled={!file || busy} onClick={() => run("preview")}>
              {busy ? "در حال پردازش..." : "پیش‌نمایش استخراج"}
            </button>
            <button className="btn-primary text-xs" disabled={!file || busy || !storeId} onClick={() => run("process")}>
              ثبت در سامانه
            </button>
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            «پیش‌نمایش» چیزی ذخیره نمی‌کند. «ثبت» در صورت اطمینان کافی، تخفیف در انتظار تأیید می‌سازد؛ در غیر این صورت
            با تصویر به صف بررسی می‌رود.
          </p>
        </div>
        <div className="flex min-h-[200px] items-center justify-center rounded-xl bg-slate-50">
          {preview ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={preview} alt="پیش‌نمایش تصویر" className="max-h-[280px] rounded-lg object-contain" />
          ) : (
            <span className="text-xs text-slate-400">تصویری انتخاب نشده</span>
          )}
        </div>
      </div>

      {error && <div className="rounded-xl bg-rose-50 px-4 py-2 text-xs font-bold text-rose-600">{error}</div>}

      {result && (
        <div className="space-y-3">
          <div
            className={`rounded-xl px-4 py-2 text-xs font-bold ${
              result.status === "discount_created"
                ? "bg-teal-50 text-teal-700"
                : result.status === "review_created"
                  ? "bg-amber-50 text-amber-700"
                  : "bg-slate-100 text-slate-600"
            }`}
          >
            {result.message}
            {result.discount_id ? ` (تخفیف #${toFa(result.discount_id)})` : ""}
            {result.review_id ? ` (مورد #${toFa(result.review_id)})` : ""}
          </div>

          <div className="grid gap-3 lg:grid-cols-2">
            <div className="card p-4">
              <h3 className="mb-2 text-sm font-black text-slate-800">اطلاعات استخراج‌شده</h3>
              {result.extracted ? (
                <ul className="space-y-1.5 text-xs text-slate-600">
                  <li>نام: <b>{result.extracted.name || "—"}</b></li>
                  <li>قیمت قبلی: {formatPrice(result.extracted.old_price)}</li>
                  <li>قیمت جدید: {formatPrice(result.extracted.new_price)}</li>
                  <li>درصد اعلام‌شده: {result.extracted.discount_percent != null ? `${toFa(result.extracted.discount_percent)}٪` : "—"}</li>
                  <li>تاریخ پایان: {result.extracted.end_date || "—"}</li>
                  <li>
                    اعتبارسنجی:{" "}
                    <span className={`badge ${result.verification === "verified" ? "bg-teal-50 text-teal-700" : "bg-amber-50 text-amber-700"}`}>
                      {result.verification === "verified" ? "تأیید" : "نیازمند دقت"}
                    </span>
                  </li>
                  <li>تطبیق با بانک محصولات: {result.product_matched ? "بله" : "خیر"}</li>
                  <li>موتور: {result.engine} (اطمینان {toFa(Math.round((result.engine_confidence || 0) * 100))}٪)</li>
                </ul>
              ) : (
                <p className="text-xs text-slate-400">چیزی استخراج نشد</p>
              )}
              {result.reasons?.length > 0 && (
                <ul className="mt-2 space-y-1 text-[11px] text-amber-700">
                  {result.reasons.map((r, i) => (
                    <li key={i}>• {r}</li>
                  ))}
                </ul>
              )}
            </div>

            <div className="card p-4">
              <h3 className="mb-2 text-sm font-black text-slate-800">متن خام OCR</h3>
              <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-[11px] leading-6 text-slate-600">
                {result.ocr_text || "(خالی)"}
              </pre>
            </div>
          </div>

          {result.image_url && (
            <div className="card p-4">
              <h3 className="mb-2 text-sm font-black text-slate-800">تصویر ذخیره‌شده</h3>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={`${API_URL}${result.image_url}`} alt="تصویر آپلودشده" className="max-h-72 rounded-lg" />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
