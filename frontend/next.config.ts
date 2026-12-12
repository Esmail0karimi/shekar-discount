import type { NextConfig } from "next";
import withSerwist from "@serwist/next";

// حالت GitHub Pages: خروجی استاتیک + داده دمو (بدون Backend)
const PAGES = process.env.NEXT_PUBLIC_DEMO === "1";
const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || "";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  ...(PAGES
    ? {
        output: "export" as const,
        basePath: BASE_PATH || "/shekar-discount",
        images: { unoptimized: true },
      }
    : { output: "standalone" as const }),
};

export default withSerwist({
  swSrc: "src/sw.ts",
  swDest: "public/sw.js",
  // در dev و حالت Pages، سرویس‌ورکر Serwist غیرفعال است (در Pages از sw-pages.js استفاده می‌شود)
  disable: process.env.NODE_ENV === "development" || PAGES,
  // ثبت SW به‌صورت دستی در layout انجام می‌شود تا مسیر basePath رعایت شود
  register: false,
  reloadOnOnline: true,
})(nextConfig);
