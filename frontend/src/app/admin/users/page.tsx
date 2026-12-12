"use client";

import { useCallback, useEffect, useState } from "react";
import type { AdminUser } from "@/lib/types";
import { adminGet, adminRequest } from "@/lib/admin";
import { formatDate, toFa } from "@/lib/format";
import { ErrorState, Loading } from "@/components/States";

const ROLE_LABEL: Record<string, string> = {
  admin: "مدیر کامل",
  editor: "ویرایشگر",
  viewer: "بیننده",
};

const emptyUser = { username: "", password: "", full_name: "", role: "viewer", is_active: true };

export default function AdminUsersPage() {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState<typeof emptyUser | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setUsers(await adminGet<AdminUser[]>("/admin/users"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "خطا در دریافت کاربران");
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
      if (editingId) {
        const payload: Record<string, unknown> = {
          full_name: form.full_name || null,
          role: form.role,
          is_active: form.is_active,
        };
        if (form.password) payload.password = form.password;
        await adminRequest("PATCH", `/admin/users/${editingId}`, payload);
        setNotice("کاربر ویرایش شد");
      } else {
        await adminRequest("POST", "/admin/users", {
          username: form.username,
          password: form.password,
          full_name: form.full_name || null,
          role: form.role,
          is_active: form.is_active,
        });
        setNotice("کاربر ساخته شد");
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

  async function toggle(user: AdminUser) {
    try {
      await adminRequest("PATCH", `/admin/users/${user.id}`, { is_active: !user.is_active });
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : "خطا در تغییر وضعیت");
    }
  }

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-black text-slate-800">مدیریت کاربران</h1>
        <button
          className="btn-primary text-xs"
          onClick={() => {
            setForm({ ...emptyUser });
            setEditingId(null);
          }}
        >
          + افزودن کاربر
        </button>
      </div>

      {notice && <div className="rounded-xl bg-teal-50 px-4 py-2 text-xs font-bold text-teal-700">{notice}</div>}

      {form && (
        <form onSubmit={save} className="card grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
          <h2 className="text-sm font-black text-slate-800 sm:col-span-2">
            {editingId ? "ویرایش کاربر" : "کاربر جدید"}
          </h2>
          <label className="text-xs font-bold text-slate-500">
            نام کاربری * {editingId && "(قابل تغییر نیست)"}
            <input
              required
              disabled={editingId !== null}
              className="input mt-1 disabled:bg-slate-50"
              dir="ltr"
              pattern="[a-zA-Z0-9_.-]{3,64}"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            {editingId ? "رمز جدید (خالی = بدون تغییر) *" : "رمز عبور * (حداقل ۸ کاراکتر)"}
            <input
              required={!editingId}
              minLength={editingId ? undefined : 8}
              className="input mt-1"
              type="password"
              dir="ltr"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            نام کامل
            <input
              className="input mt-1"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            />
          </label>
          <label className="text-xs font-bold text-slate-500">
            نقش
            <select
              className="input mt-1"
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
            >
              <option value="viewer">{ROLE_LABEL.viewer} — فقط مشاهده</option>
              <option value="editor">{ROLE_LABEL.editor} — ویرایش محتوا</option>
              <option value="admin">{ROLE_LABEL.admin} — دسترسی کامل</option>
            </select>
          </label>
          <label className="flex items-center gap-2 text-xs font-bold text-slate-600">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
            />
            حساب فعال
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

      <div className="card overflow-x-auto">
        <table className="w-full min-w-[600px] text-right text-xs">
          <thead className="bg-slate-50 text-slate-500">
            <tr>
              <th className="p-3 font-bold">کاربر</th>
              <th className="p-3 font-bold">نام کامل</th>
              <th className="p-3 font-bold">نقش</th>
              <th className="p-3 font-bold">تاریخ عضویت</th>
              <th className="p-3 font-bold">وضعیت</th>
              <th className="p-3 font-bold">عملیات</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="p-3 font-bold text-slate-800" dir="ltr">
                  {u.username}
                </td>
                <td className="p-3 text-slate-600">{u.full_name || "—"}</td>
                <td className="p-3">
                  <span
                    className={`badge ${
                      u.role === "admin"
                        ? "bg-teal-50 text-teal-700"
                        : u.role === "editor"
                          ? "bg-sky-50 text-sky-700"
                          : "bg-slate-100 text-slate-500"
                    }`}
                  >
                    {ROLE_LABEL[u.role]}
                  </span>
                </td>
                <td className="p-3 text-slate-500">{formatDate(u.created_at)}</td>
                <td className="p-3">
                  <span className={`badge ${u.is_active ? "bg-teal-50 text-teal-700" : "bg-rose-50 text-rose-600"}`}>
                    {u.is_active ? "فعال" : "غیرفعال"}
                  </span>
                </td>
                <td className="p-3">
                  <div className="flex gap-1.5">
                    <button
                      className="btn-ghost px-2 py-1 text-[11px]"
                      onClick={() => {
                        setForm({
                          username: u.username,
                          password: "",
                          full_name: u.full_name || "",
                          role: u.role,
                          is_active: u.is_active,
                        });
                        setEditingId(u.id);
                      }}
                    >
                      ویرایش
                    </button>
                    <button className="btn-ghost px-2 py-1 text-[11px]" onClick={() => toggle(u)}>
                      {u.is_active ? "غیرفعال" : "فعال"}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-[11px] text-slate-400">
        نقش‌ها: {ROLE_LABEL.admin} (همه بخش‌ها) · {ROLE_LABEL.editor} (فروشگاه، محصول، تخفیف، منابع، گزارش) ·{" "}
        {ROLE_LABEL.viewer} (فقط مشاهده API عمومی)
      </p>
    </div>
  );
}
