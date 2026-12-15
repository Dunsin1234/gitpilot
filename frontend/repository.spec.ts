import {login} from "./owner-helper";
import { test, expect } from "@playwright/test";
const issue = "Investigate the registered error handlers";
const repo = "https://github.com/pallets/flask";
test.beforeEach(async ({ page }) => {
  await page.route("**/backend/**", (r) => r.abort());
  await page.goto("/repository");
  await login(page);
  await page.locator("textarea").fill(issue);
});
test("manual analysis waits once and renders safe results", async ({
  page,
}) => {
  let calls = 0;
  let finish!: () => void;
  const waiting = new Promise<void>((resolve) => {
    finish = resolve;
  });
  await page.route("**/api/v1/tasks/analyze", async (r) => {
    calls++;
    expect(r.request().method()).toBe("POST");
    expect(r.request().postDataJSON()).toEqual({ issue, repository_url: repo });
    await waiting;
    await r.fulfill({
      json: {
        status: "completed",
        issue,
        repository_url: repo,
        commit: "abc123",
        selected_files: ["app.py"],
        execution_time: 119.51,
        analysis:
          "## Findings\n\n**Handler** [bad](javascript:alert) ![photo](https://example.org/x) <img src=x>",
        plan: "1. Check `app.py`",
      },
    });
  });
  await page.locator("[name=repository_url]").fill("  " + repo + "  ");
  await page.locator(".explorer form").evaluate((form) => {
    for (let i = 0; i < 2; i++)
      form.dispatchEvent(
        new Event("submit", { bubbles: true, cancelable: true }),
      );
  });
  await expect(page.getByRole("timer")).toContainText("1s elapsed");
  await expect(page.getByText("Analyzing…")).toBeDisabled();
  finish();
  await expect(page.locator(".markdown strong")).toHaveText("Handler");
  expect(calls).toBe(1);
  await expect(page.locator(".markdown img,.markdown a")).toHaveCount(0);
  for (const text of [repo, "abc123", "app.py", "119.51"])
    await expect(page.locator(".explorer")).toContainText(text);
  await page.getByRole("button", { name: "Plan", exact: true }).click();
  await expect(page.locator(".markdown li code")).toHaveText("app.py");
});
test("issue URL uses the GitHub endpoint and shows provider detail", async ({
  page,
}) => {
  const issue_url = repo + "/issues/12";
  await page.route("**/api/v1/tasks/github-issue", async (r) => {
    expect(r.request().method()).toBe("POST");
    expect(r.request().postDataJSON()).toEqual({ issue_url });
    await r.fulfill({
      status: 503,
      json: { detail: "GitHub access restricted or rate limited" },
    });
  });
  await page.getByRole("button", { name: "GitHub issue", exact: true }).click();
  await page.locator("[name=issue_url]").fill(" " + issue_url + " ");
  await page.getByText("Analyze issue").click();
  await expect(page.getByRole("alert")).toContainText(
    "Provider error (503). GitHub access restricted",
  );
});
test("blank URL and safe validation, server and network errors", async ({
  page,
}) => {
  await page.locator("[name=repository_url]").fill("   ");
  const responses = [
    [
      400,
      "Invalid repository name.",
      "Validation error (400). Invalid repository name.",
    ],
    [
      422,
      [
        {
          loc: ["body", "issue"],
          msg: "String should have at least 10 characters",
          input: "secret",
        },
      ],
      "Issue description should have at least 10 characters",
    ],
    [500, "Bearer secret", "Server error"],
    [0, null, "Network error"],
  ] as const;
  for (const [status, detail, message] of responses) {
    await page.route(
      "**/api/v1/tasks/analyze",
      async (r) => {
        expect(r.request().postDataJSON()).toEqual({
          issue,
          repository_url: null,
        });
        if (status) await r.fulfill({ status, json: { detail } });
        else await r.abort();
      },
      { times: 1 },
    );
    await page.getByText("Analyze issue").click();
    await expect(page.getByRole("alert")).toContainText(message);
    await expect(page.getByRole("alert")).not.toContainText("secret");
  }
});
