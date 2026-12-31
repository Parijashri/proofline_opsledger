import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ executablePath: "/usr/bin/chromium" });
try {
  const page = await browser.newPage(),
    url = "http://127.0.0.1:3091";
  page.setDefaultTimeout(15000);
  let chats = 0,
    approvals = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/chat")) chats++;
    if (r.url().endsWith("/approval")) approvals++;
  });
  await page.goto(url + "/workspace");
  const message = page.getByLabel("Message", { exact: true });
  await message.waitFor();
  await message.fill("   ");
  await message.press("Enter");
  assert.equal(chats, 0);
  console.log("Blank ignored");
  await message.fill("Refund PL-1007");
  await message.press("Enter");
  await page.keyboard.press("Enter");
  const review = page.getByRole("button", { name: "Review request" });
  await review.waitFor();
  assert.equal(chats, 1);
  console.log("Rapid enter", chats);
  await review.click();
  await page.keyboard.press("Escape");
  await page.getByRole("dialog").waitFor({ state: "hidden" });
  assert.equal(approvals, 0);
  console.log("Escape approval posts", approvals);
  const state = async () =>
    await (await page.request.get(url + "/api/state")).json();
  console.log(
    "before",
    (await state()).orders.filter((o) => o.refunded != null).length,
  );
  await review.click();
  let sent;
  const committed = new Promise((resolve) => (sent = resolve));
  await page.route("**/api/approval", async (route) => {
    const res = await route.fetch();
    console.log("server response discarded", res.status());
    sent();
    await route.abort();
  });
  await page.getByRole("button", { name: "Confirm $89.95" }).click();
  await committed;
  await page.reload();
  await message.waitFor();
  const s = await state();
  console.log(
    "after reload",
    s.operations.map((o) => o.state),
    s.orders.filter((o) => o.refunded != null).length,
    "approval requests",
    approvals,
  );
  assert.equal(s.orders.find((o) => o.id === "PL-1007").refunded, 8995);
  assert.equal(approvals, 1);
  for (const width of [360, 768, 1366]) {
    await page.setViewportSize({ width, height: 800 });
    console.log(
      "width and document width",
      width,
      await page.evaluate(() => document.documentElement.scrollWidth),
    );
  }
} finally {
  await browser.close();
}
