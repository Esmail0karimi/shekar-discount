"use client";

import { useCallback, useEffect, useState } from "react";
import type { Category, Product } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { adminRequest } from "@/lib/admin";
import { toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

const emptyProduct = {
  name: "",
  english_name: "",
  brand: "",
  category_id: "",
  barcode: "",
  weight: "",
  volume: "",
  unit: "",
  description: "",
  image_url: "",
  is_active: true,
};

export default function AdminProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState<typeof emptyProduct | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [mergeSourceId, setMergeSourceId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [p, c] = await Promise.all([
        apiGet<Product[]>("/products", { q, limit: 200 }),
        apiGet<Category[]>("/categories"),
      ]);
      setProducts(p);
      setCategories(c);
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }, [q]);

  useEffect(() => {
    const t = setTimeout(load, 300);
    return () => clearTimeout(t);
  }, [load]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setBusy(true);
    try {
      const payload = {
        name: form.name,
        english_name: form.english_name || null,
        brand: form.brand || null,
        category_id: form.category_id ? Number(form.category_id) : null,
        barcode: form.barcode || null,
        weight: form.weight ? Number(form.weight) : null,
        volume: form.volume ? Number(form.volume) : null,
        unit: form.unit || null,
        description: form.description || null,
        image_url: form.image_url || null,
        is_active: form.is_active,
      };
      if (editingId) {
        await adminRequest("PATCH", `/products/${editingId}`, payload);
        setNotice("محصول ویرایش شد");
      } else {
        await adminRequest("POST", "/products", payload);
        setNotice("محصول اضافه شد");
      }
      setForm(null);
      setEditingId(null);
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در ذخیره");
    } finally {
      setBusy(false);
    }
  }

  async function toggle(product: Product) {
    try {
      await adminRequest("PATCH", `/products/${product.id}`, {
        name: product.name,
        english_name: product.english_name,
        brand: product.brand,
        category_id: product.category_id,
        barcode: product.barcode,
        weight: product.weight,
        volume: product.volume,
        unit: product.unit,
        description: product.description,
        image_url: product.image_url,
        is_active: !product.is_active,
      });
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در تغییر وضعیت");
    }
  }

  async function merge(targetId: number) {
    if (!mergeSourceId) return;
    if (mergeSourceId === targetId) {
      alert("محصول نمی‌تواند با خودش ادغام شود");
      return;
    }
    if (!confirm("تخفیف‌ها و قیمت‌های این محصول به محصول مقصد منتقل شود؟")) return;
    setBusy(true);
    try {
      await adminRequest("POST", `/products/${mergeSourceId}/merge`, { target_id: targetId });
      setNotice("محصول ادغام شد");
      setMergeSourceId(null);
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در ادغام");
    } finally {
      setBusy(false);
    }
  }

  if (loading && products.length === 0 && !error) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-black text-slate-800">مدیریت محصولات</h1>
        <button
          className="btn-primary text-xs"
          onClick={() => {
            setForm({ ...emptyProduct });
            setEditingId(null);
          }}
        >
          + افزودن محصول
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        <input
          className="input max-w-xs"
          placeholder="جست‌وجوی نام یا برند..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        {mergeSourceId !== null && (
          <span className="rounded-lg bg-amber-50 px-3 py-2 text-[11px] font-bold text-amber-700">
            محصول منبع انتخاب شد — روی مقصد «ادغام در این‌جا» بزنید
            <button className="ms-2 underline" onClick={() => setMergeSourceId(null)}>
              لغو
            </button>
          </span>
        )}
      </div>

      {notice && <div className="rounded-xl bg-teal-50 px-4 py-2 text-xs font-bold text-teal-700">{notice}</div>}

      {form && (
        <form onSubmit={save} className="card grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
          <h2 className="text-sm font-black text-slate-800 sm:col-span-3">
            {editingId ? "ویرایش محصول" : "محصول جدید"}
          </h2>
          <label className="text-xs font-bold text-slate-500">
            نام محصول *
            <input
              required
              className="input mt-1"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            نام انگلیسی
            <input
              className="input mt-1"
              dir="ltr"
              value={form.english_name || ""}
              onChange={(e) => setForm({ ...form, english_name: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            برند
            <input
              className="input mt-1"
              value={form.brand || ""}
              onChange={(e) => setForm({ ...form, brand: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            دسته‌بندی
            <select
              className="input mt-1"
              value={form.category_id || ""}
              onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            >
              <option value="">بدون دسته</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-bold text-slate-500">
            بارکد
            <input
              className="input mt-1"
              dir="ltr"
              value={form.barcode || ""}
              onChange={(e) => setForm({ ...form, barcode: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            واحد (kg, l, ...)
            <input
              className="input mt-1"
              dir="ltr"
              value={form.unit || ""}
              onChange={(e) => setForm({ ...form, unit: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            وزن
            <input
              className="input mt-1"
              type="number"
              step="any"
              min="0"
              value={form.weight || ""}
              onChange={(e) => setForm({ ...form, weight: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            حجم
            <input
              className="input mt-1"
              type="number"
              step="any"
              min="0"
              value={form.volume || ""}
              onChange={(e) => setForm({ ...form, volume: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500 sm:col-span-2">
            تصویر (URL)
            <input
              className="input mt-1"
              dir="ltr"
              value={form.image_url || ""}
              onChange={(e) => setForm({ ...form, image_url: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500 sm:col-span-3">
            توضیحات
            <textarea
              className="input mt-1"
              rows={2}
              value={form.description || ""}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </label>
          <label className="flex items-center gap-2 text-xs font-bold text-slate-600">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
            />
            فعال
          </label>
          <div className="flex gap-2 sm:col-span-2">
            <button className="btn-primary text-xs" disabled={busy}>
              {busy ? "در حال ذخیره..." : "ذخیره"}
            </button>
            <button
              type="button"
              className="btn-ghost text-xs"
              onClick={() => {
                setForm(null);
                setEditingId(null);
              }}
            >
              انصراف
            </button>
          </div>
        </form>
      )}

      <div className="card overflow-x-auto">
        <table className="w-full min-w-[640px] text-right text-xs">
          <thead className="bg-slate-50 text-slate-500">
            <tr>
              <th className="p-3 font-bold">محصول</th>
              <th className="p-3 font-bold">برند</th>
              <th className="p-3 font-bold">بارکد</th>
              <th className="p-3 font-bold">واحد</th>
              <th className="p-3 font-bold">وضعیت</th>
              <th className="p-3 font-bold">عملیات</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {products.map((p) => (
              <tr key={p.id} className={p.merged_into_id ? "opacity-50" : ""}>
                <td className="p-3 font-bold text-slate-800">
                  {p.name}
                  {p.merged_into_id && <span className="badge ms-1 bg-slate-100 text-slate-500">ادغام‌شده</span>}
                </td>
                <td className="p-3 text-slate-600">{p.brand || "—"}</td>
                <td className="p-3 text-slate-500" dir="ltr">
                  {p.barcode || "—"}
                </td>
                <td className="p-3 text-slate-500">
                  {p.weight || p.volume
                    ? `${toFa((p.weight ?? p.volume) as number)} ${p.unit || ""}`
                    : "—"}
                </td>
                <td className="p-3">
                  <span className={`badge ${p.is_active ? "bg-teal-50 text-teal-700" : "bg-slate-100 text-slate-500"}`}>
                    {p.is_active ? "فعال" : "غیرفعال"}
                  </span>
                </td>
                <td className="p-3">
                  <div className="flex flex-wrap gap-1.5">
                    <button
                      className="btn-ghost px-2 py-1 text-[11px]"
                      onClick={() => {
                        setForm({
                          name: p.name,
                          english_name: p.english_name || "",
                          brand: p.brand || "",
                          category_id: p.category_id ? String(p.category_id) : "",
                          barcode: p.barcode || "",
                          weight: p.weight != null ? String(p.weight) : "",
                          volume: p.volume != null ? String(p.volume) : "",
                          unit: p.unit || "",
                          description: p.description || "",
                          image_url: p.image_url || "",
                          is_active: p.is_active,
                        });
                        setEditingId(p.id);
                      }}
                    >
                      ویرایش
                    </button>
                    <button className="btn-ghost px-2 py-1 text-[11px]" onClick={() => toggle(p)}>
                      {p.is_active ? "غیرفعال" : "فعال"}
                    </button>
                    {mergeSourceId !== null && mergeSourceId !== p.id && (
                      <button
                        className="btn-ghost px-2 py-1 text-[11px] text-amber-700"
                        disabled={busy}
                        onClick={() => merge(p.id)}
                      >
                        ادغام در این‌جا
                      </button>
                    )}
                    {mergeSourceId === null && (
                      <button
                        className="btn-ghost px-2 py-1 text-[11px]"
                        onClick={() => setMergeSourceId(p.id)}
                        title="انتخاب به‌عنوان محصول منبع برای ادغام"
                      >
                        ادغام...
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {products.length === 0 && (
              <tr>
                <td colSpan={6} className="p-6 text-center text-slate-400">
                  محصولی پیدا نشد
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
