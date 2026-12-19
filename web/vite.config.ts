import { appendFileSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Two classic scripts (no modules, no code splitting), so the pages also work
// when opened straight from disk: charts.js for every page, explorer.js for the
// control graph. Output goes to ../site/assets next to the hand-written site.css.
export default defineConfig(({ mode }) => {
  const explorer = mode === "explorer";
  const at = (p: string) => fileURLToPath(new URL(p, import.meta.url));
  // Bklit UI is compiled from source, so its licence has to be added by hand.
  const bklitLicence = {
    name: "bklit-licence",
    closeBundle() {
      if (!explorer) appendFileSync(at("../site/assets/charts.licenses.md"), `\n## Bklit UI (MIT)\n\n${readFileSync(at("./src/components/charts/LICENSE"), "utf8")}`);
    },
  };
  return {
    plugins: [react(), tailwindcss(), bklitLicence],
    resolve: { alias: { "@": at("./src") } },
    define: { "process.env.NODE_ENV": JSON.stringify("production") },
    publicDir: false,
    build: {
      outDir: at("../site/assets"),
      emptyOutDir: false,
      license: { fileName: explorer ? "explorer.licenses.md" : "charts.licenses.md" },
      lib: {
        entry: at(explorer ? "./src/explorer.ts" : "./src/main.tsx"),
        formats: ["iife"],
        name: explorer ? "RnaExplorer" : "RnaCharts",
        fileName: () => (explorer ? "explorer.js" : "charts.js"),
        cssFileName: explorer ? "explorer" : "charts",
      },
    },
  };
});
