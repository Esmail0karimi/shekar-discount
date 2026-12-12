"use client";

import { useEffect, useState } from "react";
import { getLastUpdated, subscribeLastUpdated } from "@/lib/api";
import { timeAgo } from "@/lib/format";

export default function LastUpdated() {
  const [at, setAt] = useState<string | null>(null);

  useEffect(() => {
    const sync = (d: Date | null) => setAt(d ? d.toISOString() : null);
    sync(getLastUpdated());
    return subscribeLastUpdated(sync);
  }, []);

  if (!at) return null;
  return (
    <p className="text-xs text-slate-400">آخرین به‌روزرسانی: {timeAgo(at)}</p>
  );
}
