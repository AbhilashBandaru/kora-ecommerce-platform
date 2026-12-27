import { expect, test } from "@playwright/test";

test.describe("KORA Storefront E2E", () => {
  test("homepage loads and navigates to shop catalog", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("KORA").first()).toBeVisible();
    await page.getByRole("link", { name: /Shop Collection/i }).click();
    await expect(page).toHaveURL(/\/shop/);
    await expect(page.getByText("All Products").first()).toBeVisible();
  });

  test("customer can sign in, add item to bag, and view checkout", async ({ page }) => {
    await page.goto("/login");
    await page.getByPlaceholder("Email address").fill("aarav@example.com");
    await page.getByPlaceholder("Password").fill("Customer@12345");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page).toHaveURL("http://localhost:5173/");
    await expect(page.getByRole("button", { name: /Aarav/i })).toBeVisible();

    await page.goto("/shop");
    await page.locator("a[href^='/products/']").first().click();
    await expect(page).toHaveURL(/\/products\//);
    await page.getByRole("button", { name: "Add to Bag", exact: true }).click();
    await expect(page.getByText(/Your Bag/i)).toBeVisible();
    await page.getByRole("link", { name: /Checkout/i }).click();
    await expect(page).toHaveURL(/\/checkout/);
    await expect(page.getByText(/Complete Your Order/i)).toBeVisible();
  });

  test("admin can sign in and view dashboard analytics", async ({ page }) => {
    await page.goto("/login");
    await page.getByPlaceholder("Email address").fill("admin@kora.example.com");
    await page.getByPlaceholder("Password").fill("Admin@12345");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page).toHaveURL(/\/admin/);
    await expect(page.getByText(/Admin Dashboard/i)).toBeVisible();
    await expect(page.getByText(/Total Revenue/i)).toBeVisible({ timeout: 10_000 });
  });
});
