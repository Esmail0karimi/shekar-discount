import type { Metadata, Viewport } from "next";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import InstallPrompt from "@/components/InstallPrompt";
import OfflineBanner from "@/components/OfflineBanner";

export const metadata: Metadata = {
  title: "شکار تخفیف ساری | مقایسه تخفیف فروشگاه‌ها",
  description:
    "سامانه جمع‌آوری و مقایسه تخفیف‌های فروشگاه‌ها و هایپرمارکت‌های شهر ساری — قیمت‌ها را مقایسه کنید و بهترین خرید را انجام دهید.",
  manifest: "/manifest.webmanifest",
  icons: {
    apple: "/icons/apple-touch-icon.png",
    icon: [
      { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { url: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
  },
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "شکار تخفیف",
  },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = {
  themeColor: "#0f766e",
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fa" dir="rtl">
      <body className="min-h-screen">
        <OfflineBanner />
        <Header />
        <InstallPrompt />
        <main className="mx-auto w-full max-w-6xl px-4 pb-24 pt-4 sm:px-6">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
