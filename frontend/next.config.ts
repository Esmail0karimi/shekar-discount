import type { NextConfig } from "next";
import withSerwist from "@serwist/next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: "standalone",
};

export default withSerwist({
  swSrc: "src/sw.ts",
  swDest: "public/sw.js",
  // در development سرویس‌ورکر فعال نمی‌شود تا HMR مختل نشود
  disable: process.env.NODE_ENV === "development",
  register: true,
  reloadOnOnline: true,
})(nextConfig);
