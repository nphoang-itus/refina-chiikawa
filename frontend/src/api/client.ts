import { hasKey, t } from "@/copy/t";
import type { components } from "@/api/schema";
import type { ReviewState, StartResponse } from "@/api/reviews";

type Schemas = components["schemas"];
export type ScenariosResponse = Schemas["ScenariosResponse"];
export type Scenario = Schemas["ScenarioOut"];
export type GeneratedScenario = Schemas["GeneratedOut"];
export type PracticeRequest = Schemas["PracticeRequest"];
export type PracticeResponse = Schemas["PracticeResponse"];
export type PathResponse = Schemas["PathResponse"];
export type PathTopic = Schemas["PathTopic"];
export type MasteryLevel = PathTopic["mastery"];
export type EventSummary = Schemas["EventSummary"];
export type EventDetail = Schemas["EventDetail"];
export type EventOrder = Schemas["EventOrder"];
export type HistoricalOut = Schemas["HistoricalOut"];
export type LessonRequest = Schemas["LessonRequest"];
export type LessonResponse = Schemas["LessonResponse"];
export type EventLessonResponse = Schemas["EventLessonResponse"];
export type SavedLesson = Schemas["SavedLesson"];
export type LessonSummary = Schemas["LessonSummary"];
export type QuizRequest = Schemas["QuizRequest"];
export type QuizResponse = Schemas["QuizResponse"];
export type AnswerResult = Schemas["AnswerResult"];
export type MeResponse = Schemas["MeResponse"];

/** An API failure mapped to a copy key (F1–F3 error envelopes). */
export class ApiFailure extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly messageKey: string,
    readonly reason?: string,
    /** `503 generation_unavailable`: the topic whose review is offered (F11). */
    readonly fallbackTopicId?: string,
  ) {
    super(userText(code, messageKey)); // the user-facing text, from copy
  }
}

/** Copy for an error. Keys whose text needs parameters (for example `{min}`) fall
 *  back to the plain `error.<code>` text. */
function userText(code: string, messageKey: string): string {
  const text = t(messageKey);
  const plain = `error.${code}`;
  return /\{\w+\}/.test(text) && hasKey(plain) ? t(plain) : text;
}

type Fetch = typeof fetch;
let fetchImpl: Fetch = (...args) => fetch(...args);

/** Tests replace the network with a fake. */
export function setFetch(impl: Fetch): void {
  fetchImpl = impl;
}

let cookiesBlocked = false;

export function areCookiesBlocked(): boolean {
  return cookiesBlocked;
}

export function newKey(): string {
  return crypto.randomUUID().replace(/-/g, "");
}

async function failure(response: Response): Promise<ApiFailure> {
  try {
    const body = (await response.json()) as {
      error?: {
        code?: string;
        message_key?: string;
        reason?: string;
        fallback_topic_id?: string;
      };
    };
    const error = body.error ?? {};
    const code = error.code ?? "request_failed";
    return new ApiFailure(
      response.status,
      code,
      error.message_key ?? `error.${code}`,
      error.reason,
      error.fallback_topic_id,
    );
  } catch {
    return new ApiFailure(
      response.status,
      "request_failed",
      "error.request_failed",
    );
  }
}

async function send(path: string, init: RequestInit): Promise<Response> {
  try {
    return await fetchImpl(path, { credentials: "same-origin", ...init });
  } catch {
    throw new ApiFailure(0, "network", "error.network");
  }
}

async function getJson<T>(path: string): Promise<T> {
  const response = await send(path, { method: "GET" });
  if (!response.ok) throw await failure(response);
  return (await response.json()) as T;
}

/**
 * POST with an idempotency key. A lost response is retried once with the same key;
 * `401 no_session` gets a fresh session from a GET and one retry. A second
 * `401` right after that means the browser blocks cookies (F1).
 */
async function post<T>(
  path: string,
  body: unknown,
  key: string = newKey(),
): Promise<T> {
  const request = () =>
    send(path, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": key },
      body: JSON.stringify(body),
    });
  let response: Response;
  try {
    response = await request();
  } catch {
    response = await request(); // automatic retry of the same request
  }
  if (response.status === 401) {
    await getJson<ScenariosResponse>("/api/scenarios");
    response = await request();
    if (response.status === 401) {
      cookiesBlocked = true;
      throw new ApiFailure(401, "cookies_blocked", "session.cookies_blocked");
    }
  }
  if (!response.ok) throw await failure(response);
  return (await response.json()) as T;
}

/** A state change without an idempotency key (account endpoints, F8). */
async function call(
  method: "POST" | "PUT" | "DELETE",
  path: string,
  body?: unknown,
): Promise<Response> {
  const response = await send(path, {
    method,
    headers:
      body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) throw await failure(response);
  return response;
}

export const api = {
  scenarios: () => getJson<ScenariosResponse>("/api/scenarios"),
  practice: (body: PracticeRequest) =>
    post<PracticeResponse>("/api/practice", body),
  /** `aiConsent` is used only for suggestion rule 3 (F9). */
  path: (aiConsent = false) =>
    getJson<PathResponse>(`/api/path${aiConsent ? "?ai_consent=true" : ""}`),
  generate: (topicId: string | null, aiConsent: boolean) =>
    post<GeneratedScenario>("/api/generated-scenarios", {
      topic_id: topicId,
      ai_consent: aiConsent,
    }),
  generated: (id: string) =>
    getJson<GeneratedScenario>(
      `/api/generated-scenarios/${encodeURIComponent(id)}`,
    ),
  event: (id: string) =>
    getJson<EventDetail>(`/api/events/${encodeURIComponent(id)}`),
  createLesson: (body: LessonRequest) =>
    post<LessonResponse | EventLessonResponse>("/api/lessons", body),
  lessons: () => getJson<Schemas["LessonsResponse"]>("/api/lessons"),
  lesson: (id: string) =>
    getJson<SavedLesson>(`/api/lessons/${encodeURIComponent(id)}`),
  answerQuiz: (body: QuizRequest) =>
    post<QuizResponse>("/api/quiz-answers", body),
  startReview: (text: string, aiConsent: boolean) =>
    post<StartResponse>("/api/reviews", { text, ai_consent: aiConsent }),
  recheck: (id: string, text: string, aiConsent: boolean) =>
    post<StartResponse>(`/api/reviews/${encodeURIComponent(id)}/recheck`, {
      text,
      ai_consent: aiConsent,
    }),
  review: (id: string) =>
    getJson<ReviewState>(`/api/reviews/${encodeURIComponent(id)}`),
  me: () => getJson<MeResponse>("/api/me"),
  setStoreReasons: async (store: boolean) =>
    (await (
      await call("PUT", "/api/me/settings", { store_reasons: store })
    ).json()) as Schemas["SettingsResponse"],
  signOut: async () => void (await call("POST", "/api/auth/sign-out")),
  deleteAccount: async () => void (await call("DELETE", "/api/me")),
  async resetSession(): Promise<void> {
    const response = await send("/api/session", { method: "DELETE" });
    if (!response.ok && response.status !== 401) throw await failure(response);
  },
};
