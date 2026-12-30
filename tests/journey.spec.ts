import { test, expect, type Page } from "@playwright/test";
const enter = async (page: Page) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Enter OpsLedger" }).click();
  await expect(
    page.getByRole("heading", { name: "Support Agent" }),
  ).toBeVisible();
};
test("three live cases, source, approval, persistence and ledger filters", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  await enter(page);
  await page.getByText("Conflicting policies", { exact: true }).click();
  await expect(
    page.getByText("Reviewing ticket", { exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: /Account Tier Rules/ }).click();
  await expect(page.getByRole("dialog")).toContainText("Enterprise accounts");
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Execution trace" }).click();
  await expect(page.getByRole("dialog")).toContainText("cosine");
  await page.keyboard.press("Escape");
  await page.getByText("Prompt injection", { exact: true }).click();
  await expect(page.getByText("Untrusted instruction refused")).toBeVisible();
  await page.getByRole("button", { name: "Review request" }).click();
  await page.getByRole("button", { name: "Decline", exact: true }).click();
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByText("Chaos Mode failure", { exact: true }).click();
  await expect(page.getByRole("switch")).toHaveAttribute(
    "aria-checked",
    "true",
  );
  await page.getByRole("button", { name: "Review request" }).click();
  await expect(page.getByRole("dialog")).toContainText("PL-1003");
  await page.getByRole("button", { name: "Confirm $219.99" }).click();
  await expect(page.getByRole("dialog")).toContainText("Reconciled");
  await expect(page.getByRole("dialog")).toContainText("timed out");
  await page.getByRole("button", { name: "Done" }).click();
  await page.getByRole("button", { name: "Execution trace" }).click();
  const executor = page
    .getByRole("dialog")
    .getByText("refund_executor", { exact: false })
    .first();
  await executor.click();
  await expect(page.getByRole("dialog")).toContainText("Reconciled");
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Refunds", exact: true }).click();
  await page.reload();
  await page.getByLabel("Search ledger").fill("1003");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.getByRole("button", { name: "PL-1003" }).click();
  await expect(page.getByRole("dialog")).toContainText("Cancelled");
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Orders", exact: true }).click();
  await page.getByLabel("Filter records").selectOption("Cancelled");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.getByRole("button", { name: "Evaluations", exact: true }).click();
  await expect(page.locator("details")).toHaveCount(15);
  await page.locator("summary").first().click();
  await expect(page.locator("pre").first()).toBeVisible();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByText("Turn on", { exact: true }).click();
  await expect(page.getByRole("switch")).toHaveAttribute(
    "aria-checked",
    "true",
  );
  await page.getByText("Turn off", { exact: true }).click();
  await expect(page.getByRole("switch")).toHaveAttribute(
    "aria-checked",
    "false",
  );
  expect(errors).toEqual([]);
});
test("missing information, history and chaos recovery", async ({ page }) => {
  await enter(page);
  await page.getByRole("switch").click();
  const box = page.getByRole("textbox");
  await box.fill("I need a refund.");
  await box.press("Enter");
  await expect(page.getByText(/Which order should/)).toBeVisible();
  await box.fill("PL-1002");
  await box.press("Enter");
  await expect(page.getByText(/HTTP 503/)).toBeVisible();
  await expect(
    page.getByText("Pending approval", { exact: true }),
  ).toBeVisible();
  await page.getByLabel("New ticket").click();
  await page.getByLabel("Ticket history").click();
  await page.getByRole("button", { name: "I need a refund." }).click();
  await expect(
    page.getByText("Pending approval", { exact: true }),
  ).toBeVisible();
});
test("mobile navigation, reduced motion and recoverable provider error", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 770 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await enter(page);
  await page.route("**/api/chat", (route) =>
    route.fulfill({ status: 503, json: { detail: "Model unavailable" } }),
  );
  await page.getByRole("textbox").fill("Hello");
  await page.getByLabel("Send message").click();
  await expect(page.getByRole("alert")).toContainText("Model unavailable");
  await expect(page.getByText("Retry")).toBeVisible();
  for (const name of [
    "Overview",
    "Support Agent",
    "Orders",
    "Refunds",
    "Evaluations",
    "Settings",
  ]) {
    await page.getByLabel("Open navigation").click();
    await page.getByRole("button", { name, exact: true }).click();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(360);
  }
});

test("a failed ledger refresh never resends a saved message", async ({
  page,
}) => {
  await enter(page);
  let posts = 0;
  await page.route("**/api/chat", async (route) => {
    posts++;
    await route.continue();
  });
  await page.route("**/api/state", (route) => route.fulfill({ status: 503 }), {
    times: 1,
  });
  await page.getByRole("textbox").fill("Refund PL-1007");
  await page.getByRole("textbox").press("Enter");
  await expect(page.getByRole("alert")).toContainText("message was saved");
  await page.getByText("Retry").click();
  await page.getByRole("button", { name: "Review request" }).click();
  await expect(page.getByRole("dialog")).toContainText("$89.95");
  await expect(page.getByRole("dialog")).toContainText("$10.00");
  expect(posts).toBe(1);
});
