import { defineConfig } from "@playwright/test";
export default defineConfig({
  workers: 1,
  outputDir: "/tmp/gitpilot-results",
  use: {
    channel: "chromium",
    baseURL: "http://127.0.0.1:5199",
    launchOptions: { args: ["--disable-gpu"] },
  },
  webServer: {
    command: "npm run dev -- --port 5199 --strictPort",
    url: "http://127.0.0.1:5199",
  },
});
