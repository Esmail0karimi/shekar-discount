const faDigits = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];

export function toFa(value: string | number): string {
  return String(value).replace(/\d/g, (d) => faDigits[Number(d)]);
}

export function formatNumber(value: number): string {
  return toFa(new Intl.NumberFormat("fa-IR").format(value));
}

const CURRENCY_LABELS: Record<string, string> = {
  IRR: "تومان",
  IRT: "تومان",
  TOMAN: "تومان",
};

export function formatPrice(value: number | null | undefined, currency = "IRR"): string {
  if (value === null || value === undefined) return "—";
  const label = CURRENCY_LABELS[currency] || currency;
  return `${formatNumber(value)} ${label}`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  try {
    return toFa(new Intl.DateTimeFormat("fa-IR", { dateStyle: "medium" }).format(new Date(value)));
  } catch {
    return value;
  }
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  try {
    return toFa(
      new Intl.DateTimeFormat("fa-IR", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value))
    );
  } catch {
    return value;
  }
}

export function timeAgo(value: string | null | undefined): string {
  if (!value) return "نامشخص";
  const diff = Date.now() - new Date(value).getTime();
  const minutes = Math.floor(diff / 60000);
  if (minutes < 1) return "همین حالا";
  if (minutes < 60) return `${toFa(minutes)} دقیقه پیش`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${toFa(hours)} ساعت پیش`;
  const days = Math.floor(hours / 24);
  return `${toFa(days)} روز پیش`;
}

export function daysLeft(endDate: string | null | undefined): number | null {
  if (!endDate) return null;
  const end = new Date(endDate).getTime();
  return Math.ceil((end - Date.now()) / 86_400_000);
}
