"use client";

import { useCallback, useEffect, useState } from "react";
import type { Category } from "@/lib/types";
import { apiGet } from "@/lib/api";
import { adminRequest } from "@/lib/admin";
import { toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

const emptyCategory = { name: "", slug: "", icon: "", parent_id: "", is_active: true };

export default function AdminCategoriesPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState<typeof emptyCategory | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setCategories(await apiGet<Category[]>("/categories"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت اطلاعات");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setBusy(true);
    try {
      const payload = {
        name: form.name,
        slug: form.slug,
        icon: form.icon || null,
        parent_id: form.parent_id ? Number(form.parent_id) : null,
        is_active: form.is_active,
      };
      if (editingId) {
        await adminRequest("PATCH", `/categories/${editingId}`, payload);
        setNotice("دسته‌بندی ویرایش شد");
      } else {
        await adminRequest("POST", "/categories", payload);
        setNotice("دسته‌بندی اضافه شد");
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

  async function remove(category: Category) {
    if (!confirm(`دسته «${category.name}» غیرفعال شود؟ محصولات آن حذف نمی‌شوند.`)) return;
    try {
      await adminRequest("DELETE", `/categories/${category.id}`);
      setNotice("دسته‌بندی غیرفعال شد");
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در حذف");
    }
  }

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-black text-slate-800">مدیریت دسته‌بندی‌ها</h1>
        <button
          className="btn-primary text-xs"
          onClick={() => {
            setForm({ ...emptyCategory });
            setEditingId(null);
          }}
        >
          + افزودن دسته
        </button>
      </div>

      {notice && <div className="rounded-xl bg-teal-50 px-4 py-2 text-xs font-bold text-teal-700">{notice}</div>}

      {form && (
        <form onSubmit={save} className="card grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
          <h2 className="text-sm font-black text-slate-800 sm:col-span-2">
            {editingId ? "ویرایش دسته‌بندی" : "دسته‌بندی جدید"}
          </h2>
          <label className="text-xs font-bold text-slate-500">
            نام دسته *
            <input
              required
              className="input mt-1"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            اسلاگ (انگلیسی) *
            <input
              required
              pattern="[a-z0-9-]+"
              className="input mt-1"
              dir="ltr"
              value={form.slug}
              onChange={(e) => setForm({ ...form, slug: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            دسته والد
            <select
              className="input mt-1"
              value={form.parent_id}
              onChange={(e) => setForm({ ...form, parent_id: e.target.value })}
            >
              <option value="">بدون والد (سطح اول)</option>
              {categories
                .filter((c) => c.id !== editingId)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
            </select>
          </label>
          <label className="text-xs font-bold text-slate-500">
            آیکون (اختیاری)
            <input
              className="input mt-1"
              dir="ltr"
              placeholder="icon name"
              value={form.icon || ""}
              onChange={(e) => setForm({ ...form, icon: e.target.value })}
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
          <div className="flex gap-2">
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

      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {categories.map((c) => {
          const parent = categories.find((p) => p.id === c.parent_id);
          return (
            <div key={c.id} className="card p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-sm font-extrabold text-slate-800">
                    {c.icon ? `${c.icon} ` : ""}
                    {c.name}
                  </p>
                  <p className="text-[11px] text-slate-400" dir="ltr">
                    /{c.slug}
                  </p>
                  <p className="text-[11px] text-slate-400">
                    {parent ? `والد: ${parent.name}` : "سطح اول"}
                  </p>
                </div>
                <div className="flex gap-1.5">
                  <button
                    className="btn-ghost px-2 py-1 text-[11px]"
                    onClick={() => {
                      setForm({
                        name: c.name,
                        slug: c.slug,
                        icon: c.icon || "",
                        parent_id: c.parent_id ? String(c.parent_id) : "",
                        is_active: c.is_active ?? true,
                      });
                      setEditingId(c.id);
                    }}
                  >
                    ویرایش
                  </button>
                  <button className="btn-ghost px-2 py-1 text-[11px] text-rose-600" onClick={() => remove(c)}>
                    غیرفعال
                  </button>
                </div>
              </div>
            </div>
          );
        })}
        {categories.length === 0 && (
          <div className="card p-6 text-center text-sm text-slate-500 sm:col-span-2 lg:col-span-3">
            دسته‌بندی‌ای ثبت نشده است ({toFa(0)} مورد)
          </div>
        )}
      </div>
    </div>
  );
}
