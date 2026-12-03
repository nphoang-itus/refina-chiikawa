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
/** Declines AI consent when the page asks for it; a preset reason does not. */
async function declineIfAsked(page) {
  const no = page.getByRole("button", { name: /Không đồng ý/ });
  if (await no.isVisible({ timeout: 1500 }).catch(() => false))
    await no.click();
}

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
/** Real /api/path with habits, a practised generated scenario, every lesson
 *  done and a generated-scenario suggestion (fixture state for the screens). */
async function fakePath(page) {
  await page.route(/\/api\/path(\?|$)/, async (route) => {
    const response = await route.fetch();
    const path = await response.json();
    for (const lesson of path.lessons) lesson.state = "done";
    const topic = path.lessons[0].topic_id;
    path.order_level = "limit";
    path.habits = [{ id: "buy_after_rise", count: 2, window: 5 }];
    path.generated = [
      { ...path.lessons[0], id: "gen_demo", order: 1, state: "done" },
    ];
    path.suggestion = { kind: "generated", id: topic };
    await route.fulfill({ response, json: path });
  });
}
/** A generated scenario built from authored scenario A, with generated labels. */
async function fakeGenerated(page) {
  await page.route(/\/api\/generated-scenarios\/gen_demo$/, async (route) => {
    const scenarios = await (
      await page.request.get(`${base}/api/scenarios`)
    ).json();
    const authored = scenarios.scenarios[0];
    await route.fulfill({
      json: {
        ...authored,
        id: "gen_demo",
        label: "generated.label",
        evidence: authored.evidence.map((e) => ({
          ...e,
          label: "generated.evidence_label",
        })),
        generated: true,
      },
    });
  });
}
const EVENT = "#/event/event_fpt_nvidia_ai_factory";
async function passConcepts(page) {
  const next = page.getByRole("button", { name: /Đã hiểu, tiếp tục/ });
  while (await next.isVisible().catch(() => false))
    await step("concept", () => next.click());
}
async function eventBuy(page) {
  await step("start order", () =>
    page.getByRole("button", { name: /Bắt đầu đặt lệnh/ }).click(),
  );
  await step("choose buy", () =>
    page.locator("label", { hasText: "Đặt lệnh mua bằng tiền ảo" }).click(),
  );
  // A fresh session starts at the `simple` level: open the full order form,
  // passing the concept cards each level introduces.
  for (let i = 0; i < 2; i++) {
    await step("order more", () =>
      page.getByRole("button", { name: /Thêm tuỳ chọn lệnh/ }).click(),
    );
    await passConcepts(page);
  }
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
  // A glossary term opened from the keyboard (F1): focus, Enter, the sheet
  // shows the term; Escape closes it and focus returns to the page.
  "glossary-term": {
    hash: "#/event/event_fpt_nvidia_ai_factory",
    act: async (page) => {
      const term = page
        .locator("main button", { hasText: /^phiên$|^Phiên$/ })
        .first();
      await term.focus();
      await page.keyboard.press("Enter");
      const sheet = page.locator("dialog[open]");
      await sheet.waitFor({ timeout: 3000 });
      if (!(await sheet.innerText()).includes("Phiên giao dịch"))
        throw new Error("glossary sheet does not show the term");
      await page.keyboard.press("Escape");
      await sheet.waitFor({ state: "hidden", timeout: 3000 });
      await page.waitForTimeout(150); // let React handle the close event
      await term.focus();
      await page.keyboard.press("Enter");
      await sheet.waitFor({ timeout: 3000 });
    },
  },
  "glossary-list": {
    hash: "#/path",
    act: async (page) => {
      await page
        .getByRole("button", { name: "Giải thích thuật ngữ" })
        .first()
        .click();
      await page.locator("dialog[open]").waitFor({ timeout: 3000 });
    },
  },
  // Guided tour (F1): the path layout, then the order process on an event.
  "tour-path": {
    hash: "#/path",
    act: async (page) => {
      await page.getByRole("button", { name: "Bắt đầu hướng dẫn" }).click();
      const card = page.getByRole("region", { name: "Hướng dẫn" });
      await card.getByRole("button", { name: /^Tiếp/ }).click();
      await page.waitForTimeout(600);
    },
  },
  "tour-event": {
    hash: "#/event/event_fpt_nvidia_ai_factory",
    act: async (page) => {
      await page.getByRole("button", { name: "Xem hướng dẫn" }).click();
      await page
        .getByRole("button", { name: /Bắt đầu đặt lệnh/ })
        .first()
        .click();
      const card = page.getByRole("region", { name: "Hướng dẫn" });
      await card.getByRole("button", { name: /^Tiếp/ }).click();
      await page
        .locator("label", { hasText: "Đặt lệnh mua bằng tiền ảo" })
        .click();
      await page.locator("#amount").fill("20000000");
      await card.getByRole("button", { name: /^Tiếp/ }).click();
      await card.getByRole("button", { name: /^Tiếp/ }).click();
      if (!(await card.innerText()).includes("Quy trình một lệnh"))
        throw new Error("tour did not reach the order process step");
      await page.waitForTimeout(600);
    },
  },
  "path-progress": { hash: "#/path", routes: fakePath },
  "path-generate-failed": {
    hash: "#/path",
    expectStatus: 503,
    routes: async (page) => {
      await fakePath(page);
      await page.route(/\/api\/generated-scenarios$/, (route) =>
        route.fulfill({
          status: 503,
          json: {
            error: {
              code: "generation_unavailable",
              message_key: "generated.unavailable",
              reason: "quota",
              fallback_topic_id: "topic_exclusive_tip",
            },
          },
        }),
      );
    },
    act: async (page) => {
      await step("generate", () =>
        page
          .getByRole("button", { name: /Tạo tình huống luyện thêm/ })
          .last()
          .click(),
      );
      await step("consent", () =>
        page.getByRole("button", { name: /Đồng ý và tiếp tục/ }).click(),
      );
      await step("wait", () =>
        page
          .getByText(/Chưa tạo được tình huống mới/)
          .first()
          .waitFor(),
      );
    },
  },
  "practice-generated": { hash: "#/practice/gen_demo", routes: fakeGenerated },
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
      // Asked only when text would go to the AI (F2, P4.8).
      await step("decline consent", () => declineIfAsked(page));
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
      // Asked only when text would go to the AI (F2, P4.8).
      await step("decline consent", () => declineIfAsked(page));
      await step("wait lesson", () =>
        page
          .getByText(/Tự kiểm tra$/)
          .first()
          .waitFor({ timeout: 5000 }),
      );
    },
  },
  "lesson-habit": {
    hash: "#/practice/scenario_a",
    routes: (page) =>
      page.route(/\/api\/lessons\/[^/]+$/, async (route) => {
        const response = await route.fetch();
        const lesson = await response.json();
        lesson.habit = {
          habit_id: "large_share",
          text: "Ở các lần gần đây, phần tiền ảo bạn đặt vào thường lớn so với ngân sách. Trong tình huống này, thử nghĩ xem nếu kịch bản bất lợi xảy ra thì phần còn lại của ngân sách ra sao.",
        };
        await route.fulfill({ response, json: lesson });
      }),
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
          .getByText(/Liên hệ với lựa chọn gần đây/)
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
  "event-concept": {
    hash: EVENT,
    act: async (page) => {
      await step("start order", () =>
        page.getByRole("button", { name: /Bắt đầu đặt lệnh/ }).click(),
      );
      await step("choose buy", () =>
        page.locator("label", { hasText: "Đặt lệnh mua bằng tiền ảo" }).click(),
      );
      await step("order more", () =>
        page.getByRole("button", { name: /Thêm tuỳ chọn lệnh/ }).click(),
      );
      await step("answer", () =>
        page.locator("label", { hasText: "10 cổ phiếu" }).click(),
      );
    },
  },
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
        // A screen that fakes an error response expects the browser's log line.
        !(
          screen.expectStatus &&
          m.text().includes(`status of ${screen.expectStatus}`)
        ) &&
        errors.push(m.text()),
    );
    page.on("pageerror", (e) => errors.push(e.message));
    // Google sign-in is not configured locally: screens that show the
    // account UI fake `GET /api/me` (and the settings call) instead.
    // Screens that need states the local backend cannot reach without AI
    // (habits, generated scenarios) patch responses here; nothing calls a model.
    if (screen.routes) await screen.routes(page);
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
