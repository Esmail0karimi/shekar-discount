// layout سروری برای پر کردن پارامترهای مسیر پویا در خروجی استاتیک (GitHub Pages)
export async function generateStaticParams() {
  try {
    const { readFileSync } = await import("fs");
    const { join } = await import("path");
    const raw = readFileSync(join(process.cwd(), "public", "demo", "data.json"), "utf-8");
    const data = JSON.parse(raw) as { products: { id: number }[] };
    return data.products.slice(0, 50).map((p) => ({ id: String(p.id) }));
  } catch {
    return [];
  }
}

export default function ProductLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
