// پس از build خروجی استاتیک (GitHub Pages): سرویس‌ورکر نسخه استاتیک + فایل nojekyll
import { copyFileSync, existsSync, writeFileSync } from "fs";
import { join } from "path";

const outDir = join(process.cwd(), "out");
if (existsSync(outDir)) {
  copyFileSync(join(process.cwd(), "public", "sw-pages.js"), join(outDir, "sw.js"));
  writeFileSync(join(outDir, ".nojekyll"), "");
  console.log("pages postbuild: sw.js + .nojekyll ready in out/");
}
