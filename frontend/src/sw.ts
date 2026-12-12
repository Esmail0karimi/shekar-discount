import {
  CacheableResponsePlugin,
  CacheFirst,
  ExpirationPlugin,
  NetworkFirst,
  Serwist,
} from "serwist";

type SWManifestEntry = string | { url: string; revision: string | null };

declare global {
  // eslint-disable-next-line no-var
  var __SW_MANIFEST: SWManifestEntry[] | undefined;
}

const serwist = new Serwist({
  // توکن دقیق `self.__SW_MANIFEST` را تغییر ندهید — Serwist همین را جایگزین می‌کند
  precacheEntries: self.__SW_MANIFEST,
  skipWaiting: true,
  clientsClaim: true,
  navigationPreload: true,
  fallbacks: {
    entries: [
      {
        url: "/offline.html",
        matcher: ({ request }) => request.mode === "navigate",
      },
    ],
  },
  runtimeCaching: [
    {
      // فایل‌های استاتیک و آثار ساخت: کش اول (Cache First)
      matcher: ({ request, url }) =>
        request.destination === "style" ||
        request.destination === "script" ||
        request.destination === "worker" ||
        request.destination === "font" ||
        request.destination === "image" ||
        url.pathname.startsWith("/_next/static/") ||
        url.pathname.startsWith("/icons/") ||
        url.pathname.startsWith("/fonts/"),
      handler: new CacheFirst({
        cacheName: "shekar-static",
        plugins: [
          new ExpirationPlugin({ maxEntries: 120, maxAgeSeconds: 60 * 60 * 24 * 30 }),
          new CacheableResponsePlugin({ statuses: [0, 200] }),
        ],
      }),
    },
    {
      // داده‌های پویا (قیمت/تخفیف): شبکه اول، کش فقط به‌عنوان پشتیبان آفلاین
      matcher: ({ url }) => url.pathname.startsWith("/api/"),
      handler: new NetworkFirst({
        cacheName: "shekar-api",
        networkTimeoutSeconds: 6,
        plugins: [
          new ExpirationPlugin({ maxEntries: 60, maxAgeSeconds: 60 * 60 * 12 }),
          new CacheableResponsePlugin({ statuses: [0, 200] }),
        ],
      }),
    },
    {
      // صفحات: شبکه اول با پشتیبان آفلاین
      matcher: ({ request }) => request.mode === "navigate",
      handler: new NetworkFirst({
        cacheName: "shekar-pages",
        networkTimeoutSeconds: 6,
        plugins: [
          new ExpirationPlugin({ maxEntries: 40, maxAgeSeconds: 60 * 60 * 24 * 7 }),
          new CacheableResponsePlugin({ statuses: [0, 200] }),
        ],
      }),
    },
  ],
});

serwist.addEventListeners();
