import { expect, type Page } from "@playwright/test";
export const fake = "mock-owner-for-playwright-only-00000000";
export async function login(page: Page) {
  await page.route("**/api/v1/auth/me", async (route) => {
    expect(route.request().headers().authorization).toBe("Bearer " + fake);
    await route.fulfill({ json: { role: "owner" } });
  });
  await page.locator("header .account").click();
  await page.getByLabel("Access token").fill(fake);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
}
