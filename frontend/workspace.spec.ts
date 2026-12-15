import { login } from "./owner-helper";
import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
const baseline = JSON.parse(
  readFileSync("../benchmarks/results/repair_baseline.json", "utf8"),
);
for (const width of [1440, 1024, 820, 768, 390, 320])
  test("responsive routes " + width, async ({ page }) => {
    await page.route("**/backend/**", (r) => r.abort());
    {
      await page.setViewportSize({ width, height: 900 });
      for (const path of [
        "/",
        "/agents",
        "/infrastructure",
        "/benchmarks",
        "/repairs",
        "/repository",
        "/settings",
      ]) {
        await page.goto(path);
        await expect(page.locator("h1").first()).toBeVisible();
        expect
          .soft(
            await page.evaluate(() => document.documentElement.scrollWidth),
            path + " " + width,
          )
          .toBeLessThanOrEqual(width);
      }
    }
  });
test("appearance and routing", async ({ page }) => {
  await page.goto("/settings");
  await page.getByRole("button", { name: "Dark", exact: true }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "Dark");
  await page.keyboard.press("Control+k");
  await page.getByLabel("Search commands").fill("Agent Architecture");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/agents/);
  await page.getByLabel("Workflow path").selectOption("Failed tests");
  await page.getByRole("button", { name: "Debugging" }).click();
  await expect(
    page.locator(".inspector").getByText("Failure → feedback"),
  ).toBeVisible();
});
test("controlled submission, polling, patch and replay", async ({ page }) => {
  let count = 0,
    complete = false;
  const task = {
    id: "case-1",
    status: "running",
    attempts: 1,
    issue: "Unexpected total",
    created_at: new Date().toISOString(),
    payload: { case_id: "buggy_cart" },
    result: {
      patch: baseline[0].patch,
      tests_passed: true,
      tests_executed: 6,
      test_result: { output: baseline[0].test_output },
    },
  };
  await page.route("**/backend/**", async (r) => {
    const path = new URL(r.request().url()).pathname;
    let json: unknown = [];
    if (path.endsWith("/cases"))
      json = [
        {
          case_id: "buggy_cart",
          name: "Shopping Cart",
          test_count: 6,
          issue: task.issue,
        },
      ];
    if (r.request().method() === "POST") {
      expect(r.request().postDataJSON()).toEqual({ case_id: "buggy_cart" });
      json = { task_id: task.id };
    }
    if (path.endsWith("/case-1")) count++;
    if (path.endsWith("/case-1"))
      json = {
        ...task,
        status: complete ? "awaiting_human_review" : "running",
      };
    if (path.endsWith("/events"))
      json = [{ id: "e", to_status: "queued", created_at: task.created_at }];
    await r.fulfill({ json });
  });
  await page.goto("/repairs");
  await login(page);
  await page.getByText("Submit repair").click();
  await expect(
    page.getByText("Monitoring task status.", { exact: false }),
  ).toBeVisible();
  complete = true;
  await expect(page.locator(".delete i").first()).toHaveText("4");
  await expect(page.locator(".delete code .hljs-keyword").first()).toHaveCSS(
    "display",
    "inline",
  );
  await expect(page.locator(".insert i").last()).toHaveText("4");
  await page.getByText("Split", { exact: true }).click();
  await expect(page.locator(".pair .insert")).toContainText("return total");
  await page.getByRole("button", { name: "Tests", exact: true }).click();
  await expect(
    page.getByText("Regression checks passed", { exact: false }),
  ).toBeVisible();
  await page.getByText("Replay", { exact: true }).click();
  const terminalCount = count;
  expect(terminalCount).toBeGreaterThan(1);
  await page.waitForTimeout(2500);
  expect(count).toBe(terminalCount);
});
test("saved patches and repository contract", async ({ page }) => {
  await page.route("**/backend/**", (r) => r.abort());
  await page.goto("/benchmarks");
  for (const r of baseline) {
    await page.getByRole("button", { name: new RegExp(r.name) }).click();
    await expect(page.locator(".insert").first()).toBeVisible();
  }
  await page.route("**/tasks/analyze", async (route) => {
    expect(route.request().postDataJSON()).toEqual({
      issue: "Investigate a crash",
      repository_url: null,
    });
    await route.fulfill({
      json: {
        issue: "Investigate a crash",
        analysis: "Analysis result",
        plan: "Check input",
        selected_files: ["main.py"],
        execution_time: 1,
      },
    });
  });
  await page.goto("/repository");
  await login(page);
  await page.locator("textarea").fill("Investigate a crash");
  await page.getByText("Analyze issue").click();
  await expect(page.getByText("main.py")).toBeVisible();
});
test("offline archive and infrastructure inspection", async ({ page }) => {
  await page.route("**/backend/**", (route) => route.abort());
  await page.goto("/repairs?saved=1");
  await expect(page.getByText("Saved benchmark · read only")).toBeVisible();
  await page.getByLabel("Saved repair").selectOption("3");
  await expect(page.locator(".archive h2")).toHaveText("Merge Intervals");
  await page.goto("/infrastructure");
  await page.locator(".vertex").filter({ hasText: "Celery" }).click();
  await expect(page.locator(".inspector")).toContainText("Unverified");
  await page.getByTitle("Toggle fullscreen").click();
  await expect(page.locator(".network")).toHaveClass(/expanded/);
  await page.getByTitle("Zoom in").click();
  await page.getByTitle("Fit graph").click();
  await page.keyboard.press("Escape");
  await expect(page.locator(".network")).not.toHaveClass(/expanded/);
});
test("recorded reliability comparison and shared request admission", async ({
  page,
}) => {
  await page.route("**/backend/**", (r) => r.abort());
  await page.goto("/benchmarks");
  const report = page.locator(".reliability");
  await expect(report.locator(".outcomes b")).toHaveText(["0/5", "5/5"]);
  await expect(report).toContainText("20.40 ms");
  await expect(report).toContainText("7.87%");
  await report.getByRole("button", { name: "Sequential" }).click();
  await expect(report.locator(".outcomes b")).toHaveText(["3/5", "5/5"]);
  await page.goto("/infrastructure");
  await page.getByRole("button", { name: "Rate limiter", exact: true }).click();
  await expect(page.locator(".inspector")).toContainText("12 RPM");
  await expect(page.locator(".lane")).toHaveCount(2);
  await page.locator(".lane button").last().click();
  await expect(page.locator(".caseReadout")).toContainText("Merge intervals");
});
