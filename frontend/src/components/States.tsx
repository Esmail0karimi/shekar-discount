export function Loading({ label = "در حال بارگذاری..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-16 text-sm text-slate-500">
      <span className="h-5 w-5 animate-spin rounded-full border-2 border-teal-600 border-t-transparent" />
      {label}
    </div>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="card p-10 text-center">
      <p className="text-sm font-bold text-slate-700">{title}</p>
      {hint && <p className="mt-1 text-xs text-slate-400">{hint}</p>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card border-rose-100 p-10 text-center">
      <p className="text-sm font-bold text-rose-600">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="btn-ghost mt-4">
          تلاش دوباره
        </button>
      )}
    </div>
  );
}
