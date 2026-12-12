"use client";

import { useEffect, useState } from "react";
import { isFavorite, toggleFavorite } from "@/lib/favorites";

export default function FavoriteButton({
  kind,
  id,
  label,
  className = "",
}: {
  kind: "product" | "discount";
  id: number;
  label: string;
  className?: string;
}) {
  const [active, setActive] = useState(false);

  useEffect(() => {
    setActive(isFavorite(kind, id));
  }, [kind, id]);

  return (
    <button
      aria-label={active ? "حذف از علاقه‌مندی" : "افزودن به علاقه‌مندی"}
      title={active ? "حذف از علاقه‌مندی" : "افزودن به علاقه‌مندی"}
      onClick={(e) => {
        e.preventDefault();
        e.stopPropagation();
        setActive(toggleFavorite(kind, id, label));
      }}
      className={`flex h-8 w-8 items-center justify-center rounded-full bg-white/90 text-lg shadow-sm ring-1 ring-slate-200 transition hover:scale-110 ${
        active ? "text-rose-600" : "text-slate-400"
      } ${className}`}
    >
      {active ? "♥" : "♡"}
    </button>
  );
}
