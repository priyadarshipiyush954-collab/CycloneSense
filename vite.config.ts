import { release } from "./server/release";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss(), {
    name: "frontend-release",
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "release.json",
        source: JSON.stringify(release("frontend-build")) });
    },
  }],
  server: {
    host: "0.0.0.0",
    port: 3000,
  },
});
