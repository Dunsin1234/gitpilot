import { test, expect, type Page } from "@playwright/test";
import { login, fake } from "./owner-helper";
async function checkStorage(page: Page) {
  const stored = await page.evaluate(() =>
    JSON.stringify([
      localStorage,
      sessionStorage,
      location.href,
      document.cookie,
    ]),
  );
  expect(stored).not.toContain(fake);
  expect(
    JSON.stringify(await page.context().storageState({ indexedDB: true })),
  ).not.toContain(fake);
}
test("public demo uses only curated recordings on every route", async ({
  page,
}) => {
  const requests: string[] = [];
  await page.route(/\/(backend|api\/v1|ready|health)(\/|$)/, (r) => {
    requests.push(r.request().url());
    return r.abort();
  });
  for (const path of [
    "/",
    "/repairs",
    "/repairs/private-id",
    "/repository",
    "/infrastructure",
    "/agents",
    "/benchmarks",
    "/settings",
  ]) {
    await page.goto(path);
    await expect(page.locator("header")).toContainText("Demo Mode");
    await expect(page.getByText("Submit repair")).toHaveCount(0);
    await expect(page.locator("textarea")).toHaveCount(0);
    if (path === "/") {
      await page.getByRole("button", { name: /Binary Search/ }).click();
      await expect(page.locator(".insert")).toContainText("left <= right");
    }
    if (path === "/repairs") {
      await page.getByText("Recorded regression output").click();
      await expect(page.locator(".archive pre")).toContainText(
        "test_empty_cart",
      );
    }
    if (path === "/repository") {
      await page.locator(".privateAction button").click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await page.keyboard.press("Escape");
    }
    if (path === "/infrastructure")
      await expect(page.locator(".lane")).toHaveCount(2);
  }
  await page.keyboard.press("Control+k");
  await expect(page.getByText("Saved · Shopping Cart")).toBeVisible();
  expect(requests).toEqual([]);
});
test("masked token, validation, configuration and network errors", async ({
  page,
}) => {
  await page.goto("/");
  await page.locator("header .account").click();
  const field = page.getByLabel("Access token");
  await expect(field).toHaveAttribute("type", "password");
  await page.getByLabel("Show token").click();
  await expect(field).toHaveAttribute("type", "text");
  for (const [status, message] of [
    [401, "Invalid access token"],
    [503, "server configuration"],
    [0, "Network error"],
    [200, "could not verify"],
  ] as const) {
    await page.route(
      "**/api/v1/auth/me",
      (r) =>
        status
          ? r.fulfill({ status, json: { detail: fake, role: "visitor" } })
          : r.abort(),
      { times: 1 },
    );
    await field.fill(fake);
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await expect(page.getByRole("alert")).toContainText(message);
    await expect(page.getByRole("alert")).not.toContainText(fake);
    await expect(field).toHaveValue("");
    await expect(field).toHaveAttribute("type", "password");
    await checkStorage(page);
  }
});
test("owner headers, private history isolation, logout and refresh", async ({
  page,
}) => {
  let calls = 0;
  const secret = "Private fixture repair";
  let first = true;
  await page.route("**/backend/**", (r) => {
    calls++;
    expect(r.request().headers().authorization).toBe("Bearer " + fake);
    const path = new URL(r.request().url()).pathname;
    const json = path.endsWith("/ready")
      ? { status: "ready", services: {} }
      : first && path.endsWith("/repairs")
        ? [{ id: "private", issue: secret, status: "running" }]
        : [];
    return r.fulfill({ json });
  });
  await page.goto("/repairs");
  await login(page);
  await expect(page.locator(".history")).toContainText(secret);
  await checkStorage(page);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.locator(".archive")).toBeVisible();
  await expect(page.getByText(secret)).toHaveCount(0);
  const end = calls;
  await page.waitForTimeout(6800);
  expect(calls).toBe(end);
  first = false;
  await login(page);
  await expect(page.getByText("No matching repairs.")).toBeVisible();
  await expect(page.getByText(secret)).toHaveCount(0);
  await page.reload();
  await expect(page.locator(".archive")).toBeVisible();
  await checkStorage(page);
});
test("expired session clears private UI and prompts for access", async ({
  page,
}) => {
  await page.route("**/backend/**", (r) =>
    r.fulfill({
      status: 401,
      json: { detail: "Invalid authentication credentials" },
    }),
  );
  await page.route("**/backend/ready", (r) =>
    r.fulfill({ json: { status: "ready" } }),
  );
  await page.goto("/repository");
  await login(page);
  await page.locator("textarea").fill("Private issue example");
  await page.getByText("Analyze issue").click();
  await expect(page.getByRole("alert")).toContainText("session ended");
  await expect(page.locator("textarea")).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(page.locator(".notes")).toBeVisible();
});
test("logout aborts an in-flight analysis", async ({ page }) => {
  await page.route("**/backend/**", (r) =>
    r.fulfill({ json: { status: "ready" } }),
  );
  let finish!: () => void;
  const pending = new Promise<void>((resolve) => {
    finish = resolve;
  });
  await page.route("**/tasks/analyze", async (r) => {
    expect(r.request().headers().authorization).toBe("Bearer " + fake);
    await pending;
    await r.fulfill({ json: { analysis: "private output" } });
  });
  await page.goto("/repository");
  await login(page);
  await page.locator("textarea").fill("Investigate this example");
  const failure = page.waitForEvent("requestfailed", (r) =>
    r.url().endsWith("/tasks/analyze"),
  );
  const started = page.waitForRequest("**/tasks/analyze");
  await page.getByText("Analyze issue").click();
  await started;
  await page.getByRole("button", { name: "Sign out" }).click();
  finish();
  await failure;
  await expect(page.locator(".notes")).toBeVisible();
  await expect(page.getByText("private output")).toHaveCount(0);
});
for (const theme of ["Light", "Dark"])
  test(theme + " owner dialog fits mobile", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/settings");
    await page.getByRole("button", { name: theme, exact: true }).click();
    await page.locator("header .account").click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    await expect(page.getByLabel("Access token")).toBeInViewport();
    await expect(page.getByText("Continue in demo mode")).toBeInViewport();
  });
