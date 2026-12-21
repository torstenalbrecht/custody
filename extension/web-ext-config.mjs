// Konfiguration für web-ext (lint, build, run, sign)
export default {
  ignoreFiles: ["test", "package.json", "package-lock.json", "node_modules", "README*.md", "dist", "web-ext-config.mjs"],
  artifactsDir: "dist",
  build: { filename: "custody-{version}.zip", overwriteDest: true },
};
