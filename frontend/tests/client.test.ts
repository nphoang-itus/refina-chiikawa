import { afterEach, expect, test } from "vitest";
import { ApiFailure, api, setFetch } from "@/api/client";

type Call = { url: string; init: RequestInit };

function fake(responses: (Response | Error)[]): Call[] {
  const calls: Call[] = [];
  setFetch(async (input, init) => {
    calls.push({ url: String(input), init: init ?? {} });
    const next = responses.shift();
    if (!next) throw new Error("no response");
    if (next instanceof Error) throw next;
    return next;
  });
  return calls;
}

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });

const header = (call: Call, name: string) =>
  new Headers(call.init.headers).get(name);

afterEach(() => setFetch(() => Promise.reject(new Error("unset"))));

test("posts with an idempotency key and same-origin credentials", async () => {
  const calls = fake([
    json(202, { report_id: "rv_1", reused: false, state: "running" }),
  ]);
  await api.startReview("nội dung", true);
  expect(calls[0].init.credentials).toBe("same-origin");
  expect(header(calls[0], "Idempotency-Key")).toMatch(/^[A-Za-z0-9_-]{16,64}$/);
  expect(JSON.parse(String(calls[0].init.body))).toEqual({
    text: "nội dung",
    ai_consent: true,
  });
});

test("a lost response is retried once with the same key", async () => {
  const calls = fake([new TypeError("lost"), json(202, { report_id: "rv_1" })]);
  await api.startReview("nội dung", true);
  expect(calls).toHaveLength(2);
  expect(header(calls[0], "Idempotency-Key")).toBe(
    header(calls[1], "Idempotency-Key"),
  );
});

test("no_session gets a session from a GET and retries once", async () => {
  const calls = fake([
    json(401, {
      error: { code: "no_session", message_key: "session.no_session" },
    }),
    json(200, { scenarios: [], budget: {} }),
    json(202, { report_id: "rv_2" }),
  ]);
  const response = await api.startReview("nội dung", true);
  expect(response.report_id).toBe("rv_2");
  expect(calls.map((c) => c.init.method)).toEqual(["POST", "GET", "POST"]);
});

test("a second no_session means cookies are blocked", async () => {
  const noSession = () =>
    json(401, {
      error: { code: "no_session", message_key: "session.no_session" },
    });
  fake([noSession(), json(200, {}), noSession()]);
  await expect(api.startReview("x", true)).rejects.toMatchObject({
    code: "cookies_blocked",
    messageKey: "session.cookies_blocked",
  });
});

test("errors map to their copy key", async () => {
  fake([
    json(503, {
      error: { code: "busy", message_key: "check.busy", reason: "budget" },
    }),
  ]);
  const error = await api.startReview("x", true).catch((e: unknown) => e);
  expect(error).toBeInstanceOf(ApiFailure);
  expect((error as ApiFailure).reason).toBe("budget");
  expect((error as ApiFailure).message).toContain("Hệ thống đang bận");
});

test("copy needing parameters falls back to the plain error text", async () => {
  fake([
    json(422, { error: { code: "too_short", message_key: "check.too_short" } }),
  ]);
  const error = (await api
    .startReview("x", true)
    .catch((e: unknown) => e)) as ApiFailure;
  expect(error.message).not.toMatch(/\{\w+\}/);
  expect(error.message).toContain("20");
});
