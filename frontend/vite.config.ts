import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
const proxy = {
  "/backend": {
    target: process.env.GITPILOT_API || "http://127.0.0.1:8001",
    rewrite: (s: string) => s.slice(8),
  },
};
export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
});
