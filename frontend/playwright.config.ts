import { defineConfig } from "@playwright/test";
const demoURL = process.env.GITPILOT_DEMO_URL;
const demoTests = "**/public-demo.spec.ts";
export default defineConfig({
  ...(demoURL ? { testMatch: demoTests } : { testIgnore: demoTests }),
  workers: 1,
  outputDir: "/tmp/gitpilot-results",
  use: {
    channel: "chromium",
    baseURL: demoURL || "http://127.0.0.1:5199",
    launchOptions: { args: ["--disable-gpu"] },
  },
  webServer: demoURL
    ? undefined
    : {
        command: "npm run dev -- --host 127.0.0.1 --port 5199 --strictPort",
        url: "http://127.0.0.1:5199",
        reuseExistingServer: false,
        timeout: 60000,
        stdout: "pipe",
        stderr: "pipe",
      },
});
