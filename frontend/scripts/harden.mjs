/* global localStorage, sessionStorage, indexedDB, getComputedStyle */
// Hardening checks (CHECKLIST P7.8) against the production build served by the
// backend with its real security headers: `pnpm build`, start the backend,
// then `pnpm harden [base]` (default http://localhost:8000).
//
// For each device (desktop Chrome, iPhone Safari on WebKit, Android Chrome,
// both phones at 360 px) and each screen it reports: requests to another
// origin, CSP violations and other console errors, browser storage in use,
// horizontal overflow, and whether data rendered as HTML ran script.
// Device runs are emulated: real phones are still to be checked by hand.
// No AI call is made: consent is never given and the review API is mocked.
import { chromium, devices, webkit } from "playwright";
import { states } from "./screens-fixtures.mjs";

const base = process.argv[2] || "http://localhost:8000";
const origin = new URL(base).origin;

const DEVICES = {
  desktop: {
    browser: chromium,
    options: { viewport: { width: 1280, height: 800 } },
  },
  iphone: {
    browser: webkit,
    options: { ...devices["iPhone 13"], viewport: { width: 360, height: 740 } },
  },
  android: {
    browser: chromium,
    options: { ...devices["Pixel 5"], viewport: { width: 360, height: 740 } },
  },
};

// A report whose data tries to inject markup: it must render as text.
const HOSTILE = "<script>window.__xss=1</script>";
const HOSTILE_IMG = '<img src=x onerror="window.__xss=2">';
const hostile = JSON.parse(JSON.stringify(states.rv_b));
hostile.report.checked_sources[0].title = HOSTILE;
hostile.report.checked_sources[0].url = "javascript:window.__xss=3";
hostile.report.claims[0].text = HOSTILE_IMG;

const SCREENS = [
  { name: "home", hash: "#/" },
  { name: "guide", hash: "#/guide" },
  { name: "path", hash: "#/path" },
  { name: "practice", hash: "#/practice/scenario_a" },
  { name: "event", hash: "#/event/event_fpt_nvidia_ai_factory" },
  { name: "check", hash: "#/check" },
  { name: "report", hash: "#/report/rv_hostile", hostile: true },
];

const problems = [];
for (const [deviceName, device] of Object.entries(DEVICES)) {
  const browser = await device.browser.launch();
  for (const screen of SCREENS) {
    const context = await browser.newContext(device.options);
    const page = await context.newPage();
    const label = `${deviceName}/${screen.name}`;
    const report = (text) => problems.push(`${label}: ${text}`);

    page.on("request", (request) => {
      const url = new URL(request.url());
      if (url.protocol === "data:" || url.protocol === "blob:") return;
      if (url.origin !== origin) report(`external request ${request.url()}`);
    });
    page.on("console", (message) => {
      const text = message.text();
      if (/Content Security Policy|Refused to/i.test(text))
        report(`CSP: ${text}`);
      else if (message.type() === "error" && !/status of 404/.test(text))
        report(`console: ${text}`);
    });
    page.on("pageerror", (error) => report(`page error: ${error.message}`));

    if (screen.hostile)
      await page.route(/\/api\/reviews\//, (route) =>
        route.fulfill({ json: hostile }),
      );

    await page.goto(`${base}/${screen.hash}`);
    await page.waitForLoadState("networkidle");

    const state = await page.evaluate(async () => ({
      local: localStorage.length,
      session: sessionStorage.length,
      databases: indexedDB.databases ? (await indexedDB.databases()).length : 0,
      overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
      xss: window.__xss ?? null,
      scripts: [...document.scripts].filter((s) => !s.src).length,
      // Touch targets below 44 × 44 px; links and glossary terms inside a line of
      // text are excepted (WCAG 2.5.8 inline exception).
      smallTargets: [
        ...document.querySelectorAll(
          "a,button,input,select,textarea,summary,[role=button]",
        ),
      ]
        .filter((el) => {
          const box = el.getBoundingClientRect();
          if (!box.width || !box.height) return false;
          if (el.tagName === "A" && getComputedStyle(el).display === "inline")
            return false;
          if (el.hasAttribute("data-term")) return false;
          return box.width < 44 || box.height < 44;
        })
        .map((el) =>
          (el.innerText || el.getAttribute("aria-label") || el.tagName)
            .trim()
            .slice(0, 30),
        ),
      // Paragraph-length text below 16 px.
      smallText: [...document.querySelectorAll("main p, main li")]
        .filter(
          (el) =>
            parseFloat(getComputedStyle(el).fontSize) < 16 &&
            el.innerText.trim().length > 60,
        )
        .map((el) => el.innerText.trim().slice(0, 30)),
    }));
    if (state.smallTargets.length)
      report(`touch targets under 44 px: ${state.smallTargets.join(" | ")}`);
    if (state.smallText.length)
      report(`paragraph text under 16 px: ${state.smallText.join(" | ")}`);
    if (state.local || state.session || state.databases)
      report(`browser storage in use ${JSON.stringify(state)}`);
    if (state.overflow) report("horizontal overflow");
    if (state.xss !== null) report(`injected script ran (${state.xss})`);
    if (state.scripts) report(`${state.scripts} inline script element(s)`);

    if (screen.hostile) {
      const body = await page.locator("main").innerText();
      if (!body.includes(HOSTILE))
        report("hostile source title not shown as text");
      if (!body.includes(HOSTILE_IMG))
        report("hostile claim not shown as text");
      if (await page.locator('a[href^="javascript:"]').count())
        report("javascript: link rendered");
    }
    console.log(`ok ${label}`);
    await context.close();
  }
  await browser.close();
}

console.log(
  problems.length
    ? `\n${problems.join("\n")}`
    : "\nAll hardening checks passed.",
);
process.exit(problems.length ? 1 : 0);
