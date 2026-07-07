import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Builds the React app to the exact path the Flask templates expect:
// michmoney/static/js/bundle.js, loaded as a classic <script> tag (IIFE).
export default defineConfig(({ mode }) => ({
  plugins: [react()],
  build: {
    outDir: "michmoney/static/js",
    emptyOutDir: true,
    sourcemap: mode === "development",
    rollupOptions: {
      input: "michmoney/js/main.jsx",
      output: {
        format: "iife",
        inlineDynamicImports: true,
        entryFileNames: "bundle.js",
        assetFileNames: "[name][extname]",
      },
    },
  },
}));
