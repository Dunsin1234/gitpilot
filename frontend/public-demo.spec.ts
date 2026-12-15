import { test, expect } from "@playwright/test";

// GITPILOT_DEMO_URL points at the public Nginx container. Never mock the API.
test("all routes stay offline and read only across direct visits and refreshes", async ({
  page,
  baseURL,
}) => {
  const violations: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (
      url.origin !== new URL(baseURL!).origin ||
      request.method() !== "GET" ||
      (!request.isNavigationRequest() &&
        !url.pathname.startsWith("/assets/")) ||
      request.headers().authorization
    )
      violations.push(url.pathname);
  });
  page.on("pageerror", (e) => violations.push(e.message));
  page.on("console", (msg) => {
    if (msg.type() === "error") violations.push(msg.text());
  });
  const routes = [
    ["/", "Engineering overview"],
    ["/repairs", "Repair workspace"],
    ["/repairs?saved=3", "Repair workspace"],
    ["/repairs/example", "Repair workspace"],
    ["/repository", "Repository analysis"],
    ["/agents", "Agent architecture"],
    ["/infrastructure", "System infrastructure"],
    ["/benchmarks", "Engineering benchmarks"],
    ["/settings", "Workspace settings"],
  ];
  for (const [path, title] of routes) {
    for (const refresh of [false, true]) {
      const response = await (refresh ? page.reload() : page.goto(path));
      expect(response?.status()).toBe(200);
      await expect(page.locator("h1").first()).toHaveText(title);
      await expect(page.locator("header")).toContainText("Demo Mode");
      await expect(
        page.locator(
          ".account,input[type=password],textarea,.privateAction button",
        ),
      ).toHaveCount(0);
      await expect(
        page.getByText(
          /Owner access|Sign in|New repair|Analyze issue|Submit repair/i,
        ),
      ).toHaveCount(0);
    }
  }
  await page.keyboard.press("Control+k");
  await expect(page.getByText("Saved · Shopping Cart")).toBeVisible();
  await expect(page.getByText(/New repair|Owner access|Sign in/i)).toHaveCount(
    0,
  );
  await page.getByText("Saved · Shopping Cart").click();
  await expect(page.locator(".insert").first()).toBeVisible();
  expect(violations).toEqual([]);
});

test("saved patches, output and walkthroughs work without owner controls", async ({
  page,
}) => {
  await page.goto("/repairs?saved=3");
  await page.reload();
  await expect(page.locator(".archive h2")).toHaveText("Merge Intervals");
  await page.getByLabel("Saved repair").selectOption("0");
  await page.getByText("Split", { exact: true }).click();
  await expect(page.locator(".pair .insert")).toContainText("return total");
  await page.getByText("Recorded regression output").click();
  await expect(page.locator(".archive pre")).toContainText("test_empty_cart");
  await page.goto("/repository");
  await expect(page.getByText(/Historical repair recordings/)).toBeVisible();
  await page.getByLabel("Saved repair").selectOption("1");
  await expect(page.locator(".notes")).toContainText("Binary search");
  await expect(page.locator(".insert")).toContainText("left <= right");
});

test("workflow, infrastructure, benchmarks and settings remain interactive", async ({
  page,
}) => {
  await page.goto("/agents");
  await page.getByLabel("Workflow path").selectOption("Failed tests");
  await page.getByRole("button", { name: "Debugging" }).click();
  await expect(page.locator(".inspector")).toContainText("Failure → feedback");
  await page.goto("/infrastructure");
  await page.locator(".vertex").filter({ hasText: "Celery" }).click();
  await expect(page.locator(".inspector")).toContainText("Unverified");
  await expect(page.locator(".lane")).toHaveCount(2);
  await page.goto("/benchmarks");
  await page.getByRole("button", { name: "Sequential" }).click();
  await expect(page.locator(".outcomes b")).toHaveText(["3/5", "5/5"]);
  await page
    .locator(".plot")
    .first()
    .locator(".recharts-bar-rectangle")
    .nth(1)
    .click();
  await expect(page.locator(".coverage h2").last()).toContainText(
    "Binary Search",
  );
  await page.goto("/settings");
  await page.getByRole("button", { name: "Dark", exact: true }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "Dark");
});

test("Nginx health, isolation, caching, security and shipped scripts", async ({
  request,
  page,
}) => {
  const health = await request.get("/healthz");
  expect(health.status()).toBe(200);
  expect(await health.text()).toBe("ok\n");
  for (const url of [
    "/api",
    "/api/",
    "/api/v1/auth/me",
    "/backend/ready",
    "/assets/missing.js",
  ]) {
    const result = await request.get(url);
    expect(result.status(), url).toBe(404);
    expect(result.headers()["cache-control"]).not.toContain("immutable");
  }
  expect((await request.post("/api/v1/tasks/analyze")).status()).toBe(404);
  const html = await request.get("/index.html");
  expect(html.headers()["cache-control"]).toBe("no-cache");
  expect(html.headers()["content-security-policy"]).toContain(
    "connect-src 'none'",
  );
  expect(html.headers()["x-content-type-options"]).toBe("nosniff");
  const scripts = new Set<string>();
  page.on("response", (r) => {
    if (r.request().resourceType() === "script") scripts.add(r.url());
  });
  for (const [path, selector] of [
    ["/", ".insert"],
    ["/agents", ".vertex"],
    ["/benchmarks", ".recharts-bar-rectangle"],
  ]) {
    await page.goto(path);
    await expect(page.locator(selector).first()).toBeVisible();
  }
  expect(scripts.size).toBeGreaterThan(3);
  for (const url of scripts) {
    const asset = await request.get(url, {
      headers: { "Accept-Encoding": "gzip" },
    });
    expect(asset.headers()["cache-control"]).toContain("immutable");
    const body = await asset.text();
    if (body.length > 2048)
      expect(asset.headers()["content-encoding"]).toBe("gzip");
    expect(
      /\/api\/v1\/|Owner sign-in|Bearer |GITPILOT_OWNER_TOKEN|mock-owner-for-playwright|task_id|worker_pid|Private fixture repair|postgres(ql)?:\/\//i.test(
        body,
      ),
      url,
    ).toBe(false);
  }
});
