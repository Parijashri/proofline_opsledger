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
  // Hold the real request until the pending UI is observed, even on fast local runs.
  let resume!: () => void;
  const gate = new Promise<void>((resolve) => {
    resume = resolve;
  });
  await page.route(
    "**/api/chat",
    async (route) => {
      await gate;
      await route.continue();
    },
    { times: 1 },
  );
  await page.getByText("Conflicting policies", { exact: true }).click();
  await expect(
    page.getByText("Reviewing ticket", { exact: false }),
  ).toBeVisible();
  resume();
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
  await expect(
    page.locator("tbody tr").filter({ hasText: "PL-1003" }),
  ).toContainText("Refunded");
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
  await expect(page.getByText("Not run in this workspace.")).toBeVisible();
  await page.getByRole("button", { name: "Run Evaluations" }).click();
  await expect(page.locator(".group details").first()).toBeVisible();
  await page.reload();
  await expect(page.locator(".group details")).toHaveCount(15);
  await expect(page.locator(".results")).toContainText("15 / 15 completed");
  await page.getByLabel("Evaluation history").selectOption("archive");
  await expect(page.locator(".results")).toContainText("Historical CLI run");
  await page.locator(".group summary").first().click();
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

test("cover links, mobile menu, theme and paper proof", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    await expect(page.locator("h1")).toHaveText("Every refund.Accounted for.");
    await expect(
      page.getByRole("link", { name: "Enter OpsLedger" }),
    ).toHaveAttribute("href", "/workspace#support-agent");
    expect(
      await page.evaluate(() =>
        [...document.querySelectorAll(".top,.ctas,.copy h1,.proofprint")].every(
          (e) => {
            const r = e.getBoundingClientRect();
            return (
              r.left >= 0 &&
              r.right <= innerWidth + 1 &&
              e.scrollWidth <= e.clientWidth + 1
            );
          },
        ),
      ),
    ).toBeTruthy();
    if (width <= 768) await page.getByLabel("Menu", { exact: true }).click();
    await page.getByRole("link", { name: "FAQ", exact: true }).click();
    await expect(page).toHaveURL(/#faq$/);
    await page.goto("/");
    await page.getByRole("link", { name: "Review request" }).click();
    await expect(page.locator("#tour h3")).toHaveText("Review the request");
    await page.getByRole("link", { name: "Explore recovery" }).click();
    await expect(page.locator("#tour h3")).toHaveText("Find the receipt");
  }
  await page.getByLabel("Use dark mode").click();
  await expect(page.locator("html")).toHaveAttribute("data-mode", "dark");
  await page.reload();
  await expect(page.getByLabel("Use light mode")).toBeVisible();
});

test("chaos burst never sends a ticket and respects reduced motion", async ({
  page,
}) => {
  let posts = 0;
  page.on("request", (r) => {
    if (/api\/(chat|approval)$/.test(r.url())) posts++;
  });
  await enter(page);
  await page.getByRole("switch").click();
  await expect(page.locator(".chaos-burst b").first()).toHaveCSS(
    "animation-name",
    "scatter",
  );
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(page.locator(".chaos-burst")).toBeHidden();
  await page.getByRole("switch").click();
  expect(posts).toBe(0);
});
test("policy search and an incomplete order complaint", async ({ page }) => {
  await enter(page);
  await page.getByRole("button", { name: "View policies" }).click();
  const library = page.getByRole("dialog");
  await expect(library.locator("details")).toHaveCount(11);
  await library.getByRole("searchbox").fill("D1");
  await library.getByText("Refund Addendum", { exact: true }).click();
  await expect(library.getByText(/D1 · Defective item waiver/)).toBeVisible();
  await page.keyboard.press("Escape");
  const box = page.getByRole("textbox");
  await box.fill("I have a problem with something I ordered");
  await box.press("Enter");
  await expect(page.getByText(/Could you share your order ID/)).toBeVisible({
    timeout: 5000,
  });
});
