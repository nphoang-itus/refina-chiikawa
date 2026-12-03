// Screenshot harness for UI work (UI-DESIGN.md): pnpm screens [baseUrl] [outDir] [filter]
// Needs the backend and `pnpm dev` running. Scenarios and practice use the real
// backend; the review API is mocked from fixtures, so no credit is spent. Consent is
// declined in practice, so no AI call is made. Writes PNGs at 375 px and 1280 px and
// reports horizontal overflow at 360 px and console errors.
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { states, sampleText } from "./screens-fixtures.mjs";

const base = process.argv[2] || "http://localhost:5173";
const out = process.argv[3] || new URL("../screens", import.meta.url).pathname;
const filter = process.argv[4] ?? "";
mkdirSync(out, { recursive: true });

const VIEWPORTS = {
  m: { width: 375, height: 812 },
  d: { width: 1280, height: 800 },
};

const step = async (label, fn) => {
  try {
    await fn();
  } catch (e) {
    console.log(`  ! ${label}: ${e.message.split("\n")[0]}`);
  }
};

// Practice steps: read -> decide (allocate 25%) -> optionally confirm to see outcomes.
async function decide(page, confirm) {
  await step("start deciding", () =>
    page.getByRole("button", { name: /Bắt đầu quyết định/ }).click(),
  );
  await step("choose allocate", () =>
    page.locator("label", { hasText: "Đặt tiền ảo" }).click(),
  );
  await step("choose 25%", () =>
    page.locator("label", { hasText: "25%" }).click(),
  );
  if (confirm)
    await step("show outcomes", () =>
      page.getByRole("button", { name: /Xem hai kịch bản/ }).click(),
    );
}

// Real event: buy 200 FPT with an LO at 113.500 (fills at the price), sell ATC.
const EVENT = "#/event/event_fpt_nvidia_ai_factory";
async function eventBuy(page) {
  await step("start order", () =>
    page.getByRole("button", { name: /Bắt đầu đặt lệnh/ }).click(),
  );
  await step("choose buy", () =>
    page.locator("label", { hasText: "Đặt lệnh mua bằng tiền ảo" }).click(),
  );
  // A fresh session starts at the `simple` level: open the full order form.
  for (let i = 0; i < 2; i++)
    await step("order more", () =>
      page.getByRole("button", { name: /Thêm tuỳ chọn lệnh/ }).click(),
    );
  await step("shares", () => page.locator("#shares").fill("200"));
  await step("LO", () =>
    page.locator("label", { hasText: "LO – lệnh giới hạn" }).click(),
  );
  await step("price", () => page.locator("#buy-price").fill("113500"));
}
async function eventSell(page) {
  await eventBuy(page);
  await step("place buy", () =>
    page.getByRole("button", { name: /^Đặt lệnh mua/ }).click(),
  );
  await step("sell in a session", () =>
    page.locator("label:has(input[name=sell-mode])").first().click(),
  );
  await step("sell date", () =>
    page.locator("label", { hasText: "26/04/2024" }).click(),
  );
  await step("ATC", () =>
    page.locator("label", { hasText: "ATC – giá đóng cửa" }).click(),
  );
}

const SCREENS = {
  home: { hash: "#/" },
  "home-signed-in": {
    hash: "#/",
    me: {
      signed_in: true,
      signin_available: true,
      retention: { signed_in_session_days: 30, inactive_account_days: 90 },
      store_reasons: false,
      store_reasons_answered: true,
      created_at: "2026-11-30T03:00:00Z",
    },
  },
  "home-help": {
    hash: "#/help",
    act: async (page) => {
      for (const summary of await page.locator("#help summary").all())
        await summary.click();
    },
  },
  path: { hash: "#/path" },
  "practice-read": { hash: "#/practice/scenario_a" },
  "practice-decide": {
    hash: "#/practice/scenario_a",
    act: (page) => decide(page, false),
  },
  "practice-outcomes": {
    hash: "#/practice/scenario_a",
    act: (page) => decide(page, true),
  },
  "practice-done": {
    hash: "#/practice/scenario_a",
    act: async (page) => {
      await decide(page, true);
      await step("choose reason", () =>
        page.locator("label:has(input[name=reason])").first().click(),
      );
      await step("get reflection", () =>
        page.getByRole("button", { name: /Nhận phản hồi/ }).click(),
      );
      // Decline consent: curated reflection, no AI call, no credit spent.
      await step("decline consent", () =>
        page.getByRole("button", { name: /Không đồng ý/ }).click(),
      );
      await step("wait reflection", () =>
        page
          .getByText(/Phản hồi từ tình huống có sẵn/)
          .first()
          .waitFor({ timeout: 5000 }),
      );
    },
  },
  // Lesson without consent: the authored lesson, no AI call, no credit spent.
  lesson: {
    hash: "#/practice/scenario_a",
    act: async (page) => {
      await decide(page, true);
      await step("open lesson", () =>
        page
          .getByRole("button", { name: /Xem bài học/ })
          .first()
          .click(),
      );
      await step("decline consent", () =>
        page.getByRole("button", { name: /Không đồng ý/ }).click(),
      );
      await step("wait lesson", () =>
        page
          .getByText(/Tự kiểm tra$/)
          .first()
          .waitFor({ timeout: 5000 }),
      );
    },
  },
  "lesson-graded": {
    hash: "#/practice/scenario_a",
    act: async (page) => {
      await decide(page, true);
      await step("open lesson", () =>
        page
          .getByRole("button", { name: /Xem bài học/ })
          .first()
          .click(),
      );
      await step("decline consent", () =>
        page.getByRole("button", { name: /Không đồng ý/ }).click(),
      );
      await step("answer", async () => {
        await page.locator("fieldset").first().waitFor({ timeout: 5000 });
        for (const set of await page.locator("fieldset").all())
          await set.locator("label").first().click();
      });
      await step("grade", () =>
        page.getByRole("button", { name: /Xem đáp án/ }).click(),
      );
      await step("wait grade", () =>
        page
          .getByText(/Mức nắm bài sau khi trả lời/)
          .waitFor({ timeout: 5000 }),
      );
    },
  },
  "event-read": { hash: EVENT },
  "event-simple": {
    hash: EVENT,
    act: async (page) => {
      await step("start order", () =>
        page.getByRole("button", { name: /Bắt đầu đặt lệnh/ }).click(),
      );
      await step("choose buy", () =>
        page.locator("label", { hasText: "Đặt lệnh mua bằng tiền ảo" }).click(),
      );
      await step("amount", () => page.locator("#amount").fill("30000000"));
    },
  },
  "event-simple-result": {
    hash: EVENT,
    act: async (page) => {
      await step("start order", () =>
        page.getByRole("button", { name: /Bắt đầu đặt lệnh/ }).click(),
      );
      await step("choose buy", () =>
        page.locator("label", { hasText: "Đặt lệnh mua bằng tiền ảo" }).click(),
      );
      await step("amount", () => page.locator("#amount").fill("30000000"));
      await step("place buy", () =>
        page.getByRole("button", { name: /^Đặt lệnh mua/ }).click(),
      );
    },
  },
  "event-term": {
    hash: EVENT,
    act: async (page) => {
      await eventBuy(page);
      await step("open term", () =>
        page.getByRole("button", { name: "Giá trần" }).click(),
      );
    },
  },
  "event-order": { hash: EVENT, act: eventBuy },
  "event-sell": { hash: EVENT, act: eventSell },
  "event-result": {
    hash: EVENT,
    act: async (page) => {
      await eventSell(page);
      await step("see result", () =>
        page.getByRole("button", { name: /Xem kết quả/ }).click(),
      );
    },
  },
  "event-chart-hover": {
    hash: EVENT,
    act: async (page) => {
      await eventSell(page);
      await step("see result", () =>
        page.getByRole("button", { name: /Xem kết quả/ }).click(),
      );
      await step("hover chart", async () => {
        const chart = page.locator("figure [role=group]").last();
        await chart.scrollIntoViewIfNeeded();
        const box = await chart.boundingBox();
        await page.mouse.move(box.x + box.width * 0.3, box.y + box.height / 2);
      });
    },
  },
  "signin-notice": {
    hash: "#/path",
    me: {
      signed_in: false,
      signin_available: true,
      retention: { signed_in_session_days: 30, inactive_account_days: 90 },
    },
    act: (page) =>
      step("open notice", () =>
        page
          .getByRole("button", { name: /Đăng nhập bằng Google/ })
          .first()
          .click(),
      ),
  },
  "signin-failed": {
    hash: "#/path?signin=failed",
    me: {
      signed_in: false,
      signin_available: true,
      retention: { signed_in_session_days: 30, inactive_account_days: 90 },
    },
  },
  "store-reasons": {
    hash: "#/path",
    me: {
      signed_in: true,
      signin_available: true,
      retention: { signed_in_session_days: 30, inactive_account_days: 90 },
      store_reasons: false,
      store_reasons_answered: false,
      created_at: new Date().toISOString(),
    },
    act: (page) => page.waitForTimeout(300),
  },
  account: {
    hash: "#/path",
    me: {
      signed_in: true,
      signin_available: true,
      retention: { signed_in_session_days: 30, inactive_account_days: 90 },
      store_reasons: true,
      store_reasons_answered: true,
      created_at: "2026-11-30T03:00:00Z",
    },
    act: async (page) => {
      await step("open account", () =>
        page
          .getByRole("button", { name: /Tài khoản/ })
          .first()
          .click(),
      );
      await step("ask delete", () =>
        page.getByRole("button", { name: /^Xoá tài khoản$/ }).click(),
      );
    },
  },
  check: {
    hash: "#/check",
    act: async (page) =>
      step("fill", () => page.locator("textarea").fill(sampleText)),
  },
  consent: {
    hash: "#/check",
    act: async (page) => {
      await step("fill", () => page.locator("textarea").fill(sampleText));
      await step("submit", () =>
        page.getByRole("button", { name: /^Kiểm tra$/ }).click(),
      );
      await page.waitForTimeout(300);
    },
  },
  "waiting-start": { hash: "#/report/rv_wait0" },
  waiting: { hash: "#/report/rv_wait" },
  busy: { hash: "#/report/rv_busy" },
  expired: { hash: "#/report/rv_gone" },
  "report-incomplete": { hash: "#/report/rv_a" },
  "report-done": { hash: "#/report/rv_b" },
  "report-nofacts": { hash: "#/report/rv_c" },
};

const TIMEOUT = 5000;
const browser = await chromium.launch(
  process.env.CHROME ? { executablePath: process.env.CHROME } : {},
);
const problems = [];
for (const [name, screen] of Object.entries(SCREENS)) {
  if (filter && !name.includes(filter)) continue;
  for (const [vk, viewport] of Object.entries(VIEWPORTS)) {
    const context = await browser.newContext({
      viewport,
      deviceScaleFactor: vk === "m" ? 2 : 1,
      locale: "vi-VN",
    });
    const page = await context.newPage();
    page.setDefaultTimeout(TIMEOUT);
    const errors = [];
    page.on(
      "console",
      (m) =>
        m.type() === "error" &&
        !/status of 404/.test(m.text()) &&
        errors.push(m.text()),
    );
    page.on("pageerror", (e) => errors.push(e.message));
    // Google sign-in is not configured locally: screens that show the
    // account UI fake `GET /api/me` (and the settings call) instead.
    if (screen.me) {
      await page.route("**/api/me", (route) =>
        route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(screen.me),
        }),
      );
      await page.route("**/api/me/settings", (route) =>
        route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ store_reasons: true }),
        }),
      );
    }
    await page.route("**/api/reviews/**", (route) => {
      const id = decodeURIComponent(
        new URL(route.request().url()).pathname.split("/").pop(),
      );
      const body = states[id];
      if (!body)
        return route.fulfill({
          status: 404,
          contentType: "application/json",
          body: JSON.stringify({
            error: { code: "not_found", message_key: "error.not_found" },
          }),
        });
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    });
    await page.goto(base + "/" + screen.hash);
    await page.waitForLoadState("networkidle");
    await page.evaluate(() => document.fonts.ready);
    if (screen.act) await screen.act(page);
    // Sticky parts render where the page is scrolled to; start from the top.
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(250);
    const file = `${out}/${name}-${vk}.png`;
    await page.screenshot({ path: file, fullPage: true });
    // 360 px overflow check on the phone pass.
    if (vk === "m") {
      await page.setViewportSize({ width: 360, height: 800 });
      await page.waitForTimeout(100);
      const over = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      if (over > 0)
        problems.push(`${name}: horizontal overflow ${over}px at 360`);
    }
    for (const e of errors) problems.push(`${name}-${vk}: console ${e}`);
    console.log(`ok ${name}-${vk}`);
    await context.close();
  }
}
await browser.close();
console.log(
  problems.length
    ? "PROBLEMS:\n" + problems.join("\n")
    : "No overflow or console errors.",
);
