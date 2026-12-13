import { defineConfig } from "vite";

export default defineConfig({
  build: {
    outDir: "build/static/frontend",
    rolldownOptions: {
      input: "frontend/main.ts",
      output: { entryFileNames: "app.js" },
    },
  },
});
