// layout سروری برای پر کردن اسلاگ‌های مسیر پویا در خروجی استاتیک (GitHub Pages)
export async function generateStaticParams() {
  try {
    const { readFileSync } = await import("fs");
    const { join } = await import("path");
    const raw = readFileSync(join(process.cwd(), "public", "demo", "data.json"), "utf-8");
    const data = JSON.parse(raw) as { stores: { slug: string }[] };
    return data.stores.slice(0, 50).map((s) => ({ slug: s.slug }));
  } catch {
    return [];
  }
}

export default function StoreLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
