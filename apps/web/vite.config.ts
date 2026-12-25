import react from "@vitejs/plugin-react";
import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";

// In development the API runs on :8000; proxying /api keeps cookies same-origin.
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    port: 5173,
    proxy: { "/api": { target: process.env.DEVFOLIO_API ?? "http://localhost:8000", changeOrigin: false } },
  },
  build: {
    // The preview runtime (Sandpack + CodeMirror) is one large lazy chunk by design.
    chunkSizeWarningLimit: 1100,
    rollupOptions: {
      output: {
        // Keep the large in-browser preview runtime out of the first page load.
        manualChunks: (id) => (id.includes("@codesandbox") || id.includes("@codemirror") ? "preview" : undefined),
      },
    },
  },
});
