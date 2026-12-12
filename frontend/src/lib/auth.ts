"use client";

import { API_URL, ApiError } from "@/lib/api";

export const USER_TOKEN_KEY = "shekar-user-token";

export function getUserToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(USER_TOKEN_KEY);
}

export function setUserToken(token: string) {
  localStorage.setItem(USER_TOKEN_KEY, token);
}

export function clearUserToken() {
  localStorage.removeItem(USER_TOKEN_KEY);
}

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
  } catch {
    return "خطای ناشناخته";
  }
}

export async function registerUser(username: string, password: string, fullName?: string): Promise<void> {
  const res = await fetch(`${API_URL}/api/v1/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, full_name: fullName || null }),
  });
  if (!res.ok) throw new ApiError(res.status, await readError(res));
}

export async function loginUser(username: string, password: string): Promise<string> {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(`${API_URL}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) throw new ApiError(res.status, await readError(res));
  const data = await res.json();
  setUserToken(data.access_token);
  return data.access_token as string;
}

export interface PublicUser {
  id: number;
  username: string;
  full_name?: string | null;
  role: string;
}

export async function fetchMe(token?: string): Promise<PublicUser | null> {
  const t = token || getUserToken();
  if (!t) return null;
  try {
    const res = await fetch(`${API_URL}/api/v1/auth/me`, {
      headers: { Authorization: `Bearer ${t}` },
    });
    if (!res.ok) return null;
    return (await res.json()) as PublicUser;
  } catch {
    return null;
  }
}
