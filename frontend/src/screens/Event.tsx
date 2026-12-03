import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import {
  ArrowRight,
  BookOpen,
  Building2,
  ChevronDown,
  Hand,
  Hourglass,
  Info,
  Landmark,
  Shapes,
  PenLine,
  ShoppingCart,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import {
  ApiFailure,
  api,
  type EventDetail,
  type PracticeRequest,
  type PracticeResponse,
} from "@/api/client";
import { useAppConfig } from "@/api/config";
import { AmountInput } from "@/components/AmountInput";
import { ConsentSheet } from "@/components/ConsentSheet";
import { GlossaryText } from "@/components/Glossary";
import { TourCoach } from "@/components/Tour";
import { useTourScreen } from "@/state/tour";
import {
  PriceChart,
  type Level,
  type Marker,
} from "@/components/event/PriceChart";
import { CitedSentences } from "@/components/event/Sources";
import { Term } from "@/components/event/Term";
import {
  ConceptCard,
  markConceptShown,
  needsConcept,
  type Concept,
} from "@/components/event/ConceptCard";
import type { components } from "@/api/schema";
import { Page, Section, StickyActions } from "@/components/Page";
import { ReflectionBlock } from "@/components/Reflection";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChoiceCard, ChoiceChip } from "@/components/ui/choice";
import { HorizontalStepper, type StepStatus } from "@/components/ui/stepper";
import { t } from "@/copy/t";
import { eventChoices, isWatch, openingLevel } from "@/lib/eventForm";
import { cn } from "@/lib/cn";
import {
  buySessionIndex,
  cashNeeded,
  firstSellIndex,
  priceProblem,
  simpleOrder,
  simulate,
  tickAt,
  type EventMarket,
  type Historical,
  type Order,
  type Session,
} from "@/lib/eventMaths";
import { formatDate, formatPct, formatVnd, parseVnd } from "@/lib/format";
import { href, navigate } from "@/lib/router";
import { useLoad, withSession } from "@/lib/useLoad";
import { getConsent } from "@/state/session";

type Choice = "buy" | "wait" | "decline";
type Stage = "read" | "order" | "sell" | "result" | "reflect";
const STAGES: Stage[] = ["read", "order", "sell", "result", "reflect"];

const CHOICE_ICON: Record<Choice, ReactNode> = {
  wait: <Hourglass />,
  decline: <Hand />,
  buy: <ShoppingCart />,
};

export function EventScreen({ id }: { id: string }) {
  const [event] = useLoad(
    () => withSession(() => api.event(id)),
    `event:${id}`,
  );
  // The user's order level comes from mastery on the server (F10).
  const [path] = useLoad(() => withSession(api.path), `event-level:${id}`);
  if (event.state === "loading" || path.state === "loading")
    return (
      <Page width="wide" flow="practice">
        <p>{t("common.loading")}</p>
      </Page>
    );
  if (event.state === "error")
    return (
      <Page width="wide" flow="practice" title={t("event.real_label")}>
        <Alert tone="warning">
          {event.status === 404 ? t("event.not_found") : event.message}
        </Alert>
        <ButtonLink
          variant="outline"
          className="mt-6"
          href={href({ name: "path" })}
        >
          {t("practice.back_path")}
        </ButtonLink>
      </Page>
    );
  return (
    <EventView
      event={event.data}
      initialLevel={openingLevel(
        event.data,
        path.state === "ready" ? path.data.order_level : "simple",
      )}
      mastery={
        path.state === "ready"
          ? Object.fromEntries(path.data.topics.map((t) => [t.id, t.mastery]))
          : {}
      }
    />
  );
}

function toMarket(event: EventDetail): EventMarket {
  return {
    sessions: event.prices.sessions,
    before: event.prices.window.before,
    lot: event.rules.lot,
    ticks: event.rules.ticks,
    settlement: event.rules.settlement_sessions,
    brokerBp: event.fees.broker_bp,
    sellTaxBp: event.fees.sell_tax_bp,
    index: event.index?.closes ?? null,
  };
}

const signed = (text: string, value: number) => (value > 0 ? `+${text}` : text);
/** 15 bp → "0,15". */
const bpText = (bp: number) => (bp / 100).toString().replace(".", ",");

type OrderLevel = components["schemas"]["OrderLevel"];
const LEVELS: OrderLevel[] = ["simple", "limit", "full"];

/** Concepts a level's order form shows (F10 “Concept introductions”). */
const ORDER_CONCEPTS: Record<OrderLevel, string[]> = {
  simple: [],
  limit: ["lot_and_tick", "price_band"],
  full: ["lot_and_tick", "price_band", "settlement", "fees_tax"],
};

function EventView({
  event,
  initialLevel,
  mastery,
}: {
  event: EventDetail;
  initialLevel: OrderLevel;
  mastery: Record<string, components["schemas"]["Level"]>;
}) {
  const market = useMemo(() => toMarket(event), [event]);
  const { data: config } = useAppConfig();
  const sessions = market.sessions;
  const buyIndex = buySessionIndex(market);
  const buySession = sessions[buyIndex];
  const decision = sessions[market.before];
  const rules = event.budget;
  // Fictional lessons carry their own label and notes (F10, SPEC §7); a
  // watch-only lesson offers waiting or declining, never a buy.
  const fictional = event.fictional;
  const watch = isWatch(event);
  const CHOICES = eventChoices(event);

  const [stage, setStage] = useState<Stage>("read");
  useTourScreen("event", stage);
  const [reached, setReached] = useState(0);
  const [budgetPreset, setBudgetPreset] = useState<number | "custom">(
    rules.default_vnd,
  );
  const [budgetInput, setBudgetInput] = useState("");
  const [choice, setChoice] = useState<Choice | null>(null);
  const [level, setLevel] = useState<OrderLevel>(initialLevel);
  // Concept cards: re-render after one is dismissed; the result card is fixed
  // when the result is first reached, so it does not vanish once marked shown.
  const [, conceptDone] = useState(0);
  const [resultConcept, setResultConcept] = useState<Concept | null>(null);
  const conceptById = (id: string) => event.concepts.find((c) => c.id === id);
  const [amountInput, setAmountInput] = useState("");
  const [sharesInput, setSharesInput] = useState("");
  const [buyType, setBuyType] = useState<"LO" | "ATO" | null>(null);
  const [buyPriceInput, setBuyPriceInput] = useState("");
  const [sellMode, setSellMode] = useState<"session" | "hold" | null>(null);
  const [sellDate, setSellDate] = useState<string | null>(null);
  const [sellType, setSellType] = useState<"LO" | "ATC" | null>(null);
  const [sellPriceInput, setSellPriceInput] = useState("");
  const [presetId, setPresetId] = useState<string | null>(null);
  const [reasonText, setReasonText] = useState("");
  const [reflection, setReflection] = useState<PracticeResponse | null>(null);
  const [requestError, setRequestError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [consentFor, setConsentFor] = useState<"reflect" | "lesson" | null>(
    null,
  );
  const stageRef = useRef<HTMLDivElement>(null);
  const firstRender = useRef(true);

  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    window.scrollTo({ top: 0 });
    stageRef.current?.focus({ preventScroll: true });
  }, [stage]);

  const go = (next: Stage) => {
    setReached((r) => Math.max(r, STAGES.indexOf(next)));
    setStage(next);
  };
  // A change invalidates later steps and the reflection.
  const edit =
    (cap: Stage) =>
    <T,>(set: (v: T) => void) =>
    (value: T) => {
      set(value);
      setReflection(null);
      setRequestError(null);
      setReached((r) => Math.min(r, STAGES.indexOf(cap)));
    };
  const editOrder = edit("order");
  const editSell = edit("sell");
  const editReason = edit("result");

  // ---- budget and buy order -------------------------------------------
  const budget =
    budgetPreset === "custom" ? parseVnd(budgetInput) : budgetPreset;
  const budgetValid =
    budget !== null && budget >= rules.min_vnd && budget <= rules.max_vnd;
  const shares = parseVnd(sharesInput);
  const buyPrice = parseVnd(buyPriceInput);
  const buyTick = tickAt(market, buyPrice ?? buySession.reference);

  // Each problem has its own line under its field (F10: invalid input says why).
  const sharesOk = shares !== null && shares > 0 && shares % market.lot === 0;
  const sharesError =
    sharesInput && !sharesOk ? t("event.err_lot", { lot: market.lot }) : null;
  const buyProblem =
    buyType === "LO" ? priceProblem(market, buySession, buyPrice) : null;
  const priceError =
    !buyPriceInput || buyProblem === null
      ? null
      : buyProblem === "band"
        ? t("event.err_band", {
            floor: formatVnd(buySession.floor),
            ceiling: formatVnd(buySession.ceiling),
          })
        : buyProblem === "tick"
          ? t("event.err_tick", { tick: formatVnd(buyTick) })
          : t("event.err_missing");
  // `simple`: the user gives an amount; the app sets the shares, an ATO buy
  // and an ATC sell in the last session (F10 “Order levels”).
  const simple = level === "simple";
  const amount = parseVnd(amountInput);
  const simplePick =
    simple && choice === "buy" && amount !== null
      ? simpleOrder(market, amount)
      : null;
  const amountError =
    simple && amountInput && simplePick === null
      ? t("event.amount_too_small", {
          lot: market.lot,
          ceiling: formatVnd(buySession.ceiling),
        })
      : null;
  const draft: Order | null = simple
    ? simplePick && { shares: simplePick.shares, buy: simplePick.buy }
    : choice === "buy" && sharesOk && buyType !== null && buyProblem === null
      ? {
          shares: shares!,
          buy:
            buyType === "LO"
              ? { type: "LO", price_vnd: buyPrice }
              : { type: "ATO" },
        }
      : null;
  const needValue = draft
    ? draft.shares *
      (draft.buy.type === "LO" ? draft.buy.price_vnd! : buySession.ceiling)
    : null;
  const need = draft ? cashNeeded(market, draft) : null;
  const cashError =
    need !== null && budget !== null && need > budget
      ? t("event.err_cash", {
          cash: formatVnd(need),
          budget: formatVnd(budget),
        })
      : null;
  const buyOrder: Order | null =
    draft && budgetValid && cashError === null ? draft : null;
  const orderReady =
    budgetValid && (choice === "wait" || choice === "decline" || !!buyOrder);

  // The simulation is a few integer operations: computed on every render.
  const buyOnly =
    buyOrder && budget !== null
      ? simulate(market, budget, { ...buyOrder, sell: null })
      : null;
  const buyFill =
    buyOnly && buyOnly.ok && buyOnly.historical.buy?.filled
      ? buyOnly.historical.buy
      : null;

  // ---- sell -----------------------------------------------------------
  const sellFrom = firstSellIndex(market);
  const sellSessions = sessions.slice(sellFrom);
  const sellSession = sessions.find((s) => s.date === sellDate) ?? null;
  const sellPrice = parseVnd(sellPriceInput);
  let sellError: string | null = null;
  let sellReady = false;
  if (sellMode === "hold") sellReady = true;
  else if (sellMode === "session" && sellSession && sellType) {
    if (sellType === "ATC") sellReady = true;
    else {
      const problem = priceProblem(market, sellSession, sellPrice);
      if (problem === "missing")
        sellError = sellPriceInput ? t("event.err_missing") : "";
      else if (problem === "band")
        sellError = t("event.err_band", {
          floor: formatVnd(sellSession.floor),
          ceiling: formatVnd(sellSession.ceiling),
        });
      else if (problem === "tick")
        sellError = t("event.err_tick", {
          tick: formatVnd(tickAt(market, sellPrice ?? sellSession.reference)),
        });
      else sellReady = true;
    }
  }

  // Below `full` the app sells with ATC in the last session.
  const autoSell = level !== "full";
  const lastSession = sessions[sessions.length - 1];
  const finalOrder: Order | null =
    choice === "buy" && buyOrder
      ? {
          ...buyOrder,
          sell: autoSell
            ? { date: lastSession.date, type: "ATC" }
            : buyFill && sellMode === "session" && sellSession && sellType
              ? sellType === "LO"
                ? { date: sellSession.date, type: "LO", price_vnd: sellPrice }
                : { date: sellSession.date, type: "ATC" }
              : null,
        }
      : null;

  const simulated =
    budget !== null && orderReady ? simulate(market, budget, finalOrder) : null;
  const local = simulated?.ok ? simulated.historical : null;

  const server =
    reflection && "historical" in reflection.consequences
      ? reflection.consequences.historical
      : null;
  const historical: Historical | null = (server as Historical | null) ?? local;

  // ---- reason, reflection and lesson ----------------------------------
  const customReason = reasonText.trim();
  const reasonMax = config?.client.reason_max_chars ?? 0;
  const reasonTooLong = reasonMax > 0 && [...customReason].length > reasonMax;
  const hasReason = presetId !== null || customReason.length > 0;
  const reasonShown =
    presetId !== null
      ? event.reasons.find((r) => r.id === presetId)?.text
      : customReason;

  const baseBody = (aiConsent: boolean, withReason: boolean) => ({
    scenario_id: event.id,
    choice: choice as Choice,
    virtual_budget_vnd: budget as number,
    order: finalOrder,
    reason:
      withReason && hasReason && !reasonTooLong
        ? presetId !== null
          ? { preset_id: presetId }
          : { text: customReason }
        : null,
    ai_consent: aiConsent,
  });

  const failed = (error: unknown) =>
    setRequestError(
      error instanceof ApiFailure ? error.message : t("error.request_failed"),
    );

  const requestReflection = (aiConsent: boolean) => {
    setSending(true);
    setRequestError(null);
    api
      .practice(baseBody(aiConsent, true) as PracticeRequest)
      .then((response) => {
        setReflection(response);
        go("reflect");
      }, failed)
      .finally(() => setSending(false));
  };

  const createLesson = (aiConsent: boolean) => {
    setSending(true);
    setRequestError(null);
    api.createLesson(baseBody(aiConsent, true) as PracticeRequest).then(
      (lesson) => navigate({ name: "lesson", id: lesson.lesson_id }),
      (error: unknown) => {
        setSending(false);
        failed(error);
      },
    );
  };

  const ask = (what: "reflect" | "lesson") => {
    const consent = getConsent();
    // An event answers a preset reason itself (F2): nothing goes to the AI.
    const sends = what === "lesson" || presetId === null;
    if (consent === "unknown" && sends) return setConsentFor(what);
    const accepted = consent === "accepted";
    if (what === "lesson") createLesson(accepted);
    else requestReflection(accepted);
  };

  const pendingConcept =
    choice === "buy" && budgetValid
      ? ORDER_CONCEPTS[level]
          .map(conceptById)
          .find((c): c is Concept => needsConcept(c, mastery))
      : undefined;

  // A locked session met by the order is introduced on the result.
  const enterResult = () => {
    const sold = finalOrder?.sell
      ? sessions.find((x) => x.date === finalOrder.sell!.date)
      : undefined;
    const locked =
      choice === "buy" &&
      (buySession.low === buySession.ceiling ||
        (buyFill !== null && sold !== undefined && sold.high === sold.floor));
    const card = conceptById("locked_session");
    if (locked && !resultConcept && needsConcept(card, mastery)) {
      markConceptShown(card.id);
      setResultConcept(card);
    }
    go("result");
  };

  // ---- stepper --------------------------------------------------------
  const sellApplies = choice === "buy" && buyFill !== null && !autoSell;
  const stageIndex = STAGES.indexOf(stage);
  const steps = STAGES.map((key, index) => ({
    key,
    label: t(`event.step_${key}`),
    status: (index === stageIndex
      ? "active"
      : index <= reached && (key !== "sell" || sellApplies)
        ? "done"
        : "waiting") as StepStatus,
    onSelect:
      index <= reached &&
      index !== stageIndex &&
      (key !== "sell" || sellApplies)
        ? () => go(key)
        : undefined,
  }));

  const placeBuy = () => {
    if (!orderReady) return;
    if (sellApplies) go("sell");
    else enterResult();
  };

  // Raising the level keeps what the user has: the computed shares carry over.
  const raiseLevel = () => {
    const next = LEVELS[LEVELS.indexOf(level) + 1];
    if (!next) return;
    if (simple && simplePick) {
      setSharesInput(String(simplePick.shares));
      setBuyType("ATO");
    }
    editOrder(setLevel)(next);
  };

  const before = sessions.slice(0, market.before + 1);
  const context = (
    <>
      <Section
        title={t("event.context_title", {
          date: formatDate(event.decision_date),
        })}
        icon={<Landmark />}
        tour="event-sources"
      >
        <CitedSentences sentences={event.context} sources={event.sources} />
      </Section>
      <Section
        title={t("event.chart_before", { date: formatDate(decision.date) })}
        className="mt-8"
        tour="event-chart"
      >
        <PriceChart
          sessions={before}
          ticker={event.company.ticker}
          next={buySession}
        />
      </Section>
    </>
  );

  return (
    <Page
      width="wide"
      flow="practice"
      glossary
      tour
      eyebrow={
        <div className="flex flex-wrap gap-2">
          {fictional ? (
            <Badge icon={<Shapes />}>{t("event.fictional_label")}</Badge>
          ) : (
            <Badge tone="accent" icon={<Landmark />}>
              {t("event.real_label")}
            </Badge>
          )}
          <Badge icon={<Building2 />}>
            {event.company.ticker} · {event.company.exchange}
          </Badge>
        </div>
      }
      title={event.title}
      lead={
        <>
          <span className="block font-medium text-foreground">
            {event.company.name}
          </span>
          <span className="mt-1 block">
            <GlossaryText
              text={t(fictional ? "event.fictional_note" : "event.note")}
            />
          </span>
        </>
      }
    >
      <TourCoach
        part="event"
        stage={stage}
        skip={watch ? ["order", "process", "more"] : undefined}
      />
      <div className="lg:grid lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-10">
        <aside
          className={cn(
            "lg:sticky lg:top-24 lg:self-start",
            stage !== "read" && "hidden lg:block",
          )}
        >
          <div
            tabIndex={0}
            aria-label={t("event.step_read")}
            className="rounded-card bg-sunken/70 p-4 sm:p-6 lg:max-h-[calc(100dvh-8rem)] lg:overflow-y-auto"
          >
            {context}
          </div>
        </aside>

        <div className="mt-8 lg:mt-0">
          <Card
            data-tour="event-stepper"
            className="sticky top-16 z-10 py-3 sm:py-3 lg:top-24"
          >
            <HorizontalStepper steps={steps} label={t("event.progress")} />
          </Card>

          {stage !== "read" && (
            <details className="group mt-4 rounded-card bg-sunken/70 lg:hidden">
              <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-2 px-4 font-medium">
                <span className="flex items-center gap-2">
                  <Landmark aria-hidden className="size-5" />
                  {t("practice.review_materials")}
                </span>
                <ChevronDown
                  aria-hidden
                  className="size-5 group-open:rotate-180"
                />
              </summary>
              <div className="px-4 pb-4">{context}</div>
            </details>
          )}

          <div
            ref={stageRef}
            tabIndex={-1}
            aria-label={t(`event.step_${stage}`)}
            className="mt-4 space-y-4 focus:outline-none"
          >
            {stage === "read" && (
              <Card>
                <h2 className="flex items-center gap-2 text-lg font-semibold">
                  <BookOpen aria-hidden className="size-5" />
                  {t("event.step_read")}
                </h2>
                <p className="mt-2 text-muted-foreground">
                  <GlossaryText
                    text={t("event.read_hint", {
                      date: formatDate(decision.date),
                    })}
                  />
                </p>
                <StickyActions>
                  <Button
                    size="lg"
                    data-tour="event-start"
                    onClick={() => go("order")}
                  >
                    {t("event.start_order")}
                    <ArrowRight aria-hidden />
                  </Button>
                </StickyActions>
              </Card>
            )}

            {stage === "order" && (
              <>
                <Card data-tour="event-budget">
                  <h2 className="text-lg font-semibold">
                    {t("practice.budget_title")}
                  </h2>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {rules.presets_vnd.map((preset) => (
                      <ChoiceChip
                        key={preset}
                        name="budget"
                        checked={budgetPreset === preset}
                        onChange={() => editOrder(setBudgetPreset)(preset)}
                      >
                        {formatVnd(preset)}
                      </ChoiceChip>
                    ))}
                    <ChoiceChip
                      name="budget"
                      checked={budgetPreset === "custom"}
                      onChange={() => editOrder(setBudgetPreset)("custom")}
                    >
                      {t("practice.budget_custom")}
                    </ChoiceChip>
                  </div>
                  {budgetPreset === "custom" && (
                    <AmountInput
                      id="budget-custom"
                      label={t("practice.budget_custom")}
                      value={budgetInput}
                      onChange={editOrder(setBudgetInput)}
                      invalid={
                        budgetInput && !budgetValid
                          ? t("practice.budget_invalid", {
                              min: formatVnd(rules.min_vnd),
                              max: formatVnd(rules.max_vnd),
                            })
                          : null
                      }
                    />
                  )}
                </Card>

                <Card data-tour="event-choice">
                  <h2 className="text-lg font-semibold">
                    {t("practice.choice_title")}
                  </h2>
                  {watch && (
                    <p className="mt-2 text-muted-foreground">
                      <GlossaryText text={t("event.watch_note")} />
                    </p>
                  )}
                  <div className="mt-3 grid gap-2">
                    {CHOICES.map((value) => (
                      <ChoiceCard
                        key={value}
                        name="choice"
                        icon={CHOICE_ICON[value]}
                        checked={choice === value}
                        onChange={() => editOrder(setChoice)(value)}
                      >
                        {value === "buy"
                          ? t("event.choice_buy")
                          : t(`practice.choice_${value}`)}
                      </ChoiceCard>
                    ))}
                  </div>
                </Card>

                {pendingConcept && (
                  <ConceptCard
                    key={pendingConcept.id}
                    concept={pendingConcept}
                    onDone={() => conceptDone((n) => n + 1)}
                  />
                )}

                {choice === "buy" && budgetValid && !pendingConcept && (
                  <Card data-tour="event-order">
                    <h2 className="text-lg font-semibold">
                      {t("event.session_title", {
                        date: formatDate(buySession.date),
                      })}
                    </h2>
                    <p className="mt-1 text-sm text-muted-foreground">
                      <GlossaryText text={t("event.session_hint")} />
                    </p>
                    <p className="mt-3 rounded-control bg-sunken px-4 py-3 text-sm">
                      <span className="block font-medium">
                        {t("path.order_level_title")}
                      </span>
                      <GlossaryText text={t(`path.order_level_${level}`)} />
                    </p>
                    {simple ? (
                      <>
                        <AmountInput
                          id="amount"
                          label={t("event.amount_title")}
                          value={amountInput}
                          onChange={editOrder(setAmountInput)}
                          invalid={amountError}
                        />
                        {simplePick && need !== null && (
                          <p className="mt-5 rounded-control bg-accent-soft px-4 py-3">
                            <GlossaryText
                              text={t("event.simple_shares", {
                                shares: simplePick.shares,
                                lots: simplePick.shares / market.lot,
                                cash: formatVnd(need),
                              })}
                            />
                          </p>
                        )}
                      </>
                    ) : (
                      <>
                        {/* Band, tick and lot are shown before any input (F10). */}
                        <dl className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
                          {[
                            ["reference", formatVnd(buySession.reference)],
                            ["ceiling", formatVnd(buySession.ceiling)],
                            ["floor", formatVnd(buySession.floor)],
                            ["tick", formatVnd(buyTick)],
                            ["lot", t("event.lot_value", { lot: market.lot })],
                          ].map(([key, value]) => (
                            <div
                              key={key}
                              className="rounded-control bg-sunken px-3 py-2"
                            >
                              <dt className="text-sm text-muted-foreground">
                                <Term id={key}>{t(`event.${key}`)}</Term>
                              </dt>
                              <dd className="font-semibold whitespace-nowrap tabular-nums">
                                {value}
                              </dd>
                            </div>
                          ))}
                        </dl>

                        <AmountInput
                          id="shares"
                          label={t("event.shares_label")}
                          value={sharesInput}
                          onChange={editOrder(setSharesInput)}
                          hint={t("event.shares_hint", { lot: market.lot })}
                          invalid={sharesError}
                        />

                        <fieldset className="mt-5">
                          <legend className="font-medium">
                            {t("event.buy_type")}
                          </legend>
                          <div className="mt-2 grid gap-2 sm:grid-cols-2">
                            {(["LO", "ATO"] as const).map((type) => (
                              <ChoiceCard
                                key={type}
                                name="buy-type"
                                checked={buyType === type}
                                onChange={() => editOrder(setBuyType)(type)}
                                hint={t(`glossary.${type.toLowerCase()}.body`)}
                              >
                                {t(`event.type_${type}`)}
                              </ChoiceCard>
                            ))}
                          </div>
                        </fieldset>

                        {buyType === "LO" && (
                          <AmountInput
                            id="buy-price"
                            label={t("event.buy_price")}
                            value={buyPriceInput}
                            onChange={editOrder(setBuyPriceInput)}
                            hint={t("event.price_hint", {
                              floor: formatVnd(buySession.floor),
                              ceiling: formatVnd(buySession.ceiling),
                            })}
                            invalid={priceError}
                          />
                        )}
                      </>
                    )}

                    {!simple && need !== null && needValue !== null && (
                      <p className="mt-5 rounded-control bg-accent-soft px-4 py-3">
                        {t("event.cash_needed", {
                          cash: formatVnd(need),
                          fee: formatVnd(need - needValue),
                        })}
                        {buyType === "ATO" && (
                          <span className="mt-1 block text-sm text-muted-foreground">
                            {t("event.cash_ato")}
                          </span>
                        )}
                      </p>
                    )}
                    {cashError && (
                      <p className="mt-3 text-sm text-danger">{cashError}</p>
                    )}
                    {level !== "full" && (
                      <Button
                        variant="outline"
                        className="mt-5"
                        data-tour="event-more"
                        onClick={raiseLevel}
                      >
                        <SlidersHorizontal aria-hidden />
                        {t("event.order_more")}
                      </Button>
                    )}
                  </Card>
                )}

                <StickyActions>
                  <Button
                    size="lg"
                    data-tour="event-place"
                    disabled={!orderReady || !!pendingConcept}
                    onClick={placeBuy}
                  >
                    {choice === "buy"
                      ? t("event.place_buy")
                      : t("event.see_result")}
                    <ArrowRight aria-hidden />
                  </Button>
                </StickyActions>
              </>
            )}

            {(stage === "sell" || stage === "result" || stage === "reflect") &&
              budget !== null && (
                <OrderRecap
                  choice={choice as Choice}
                  order={buyOrder}
                  budget={budget}
                  onEdit={() => go("order")}
                />
              )}

            {stage === "sell" && buyFill && buyOrder && (
              <>
                <div data-tour="event-fill">
                  <BuyFillNote
                    order={buyOrder}
                    session={buySession}
                    fill={buyFill}
                  />
                </div>
                <Card data-tour="event-sell">
                  <h2 className="text-lg font-semibold">
                    {t("event.sell_title")}
                  </h2>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {t("event.sell_settlement", {
                      buy: formatDate(buySession.date),
                      from: formatDate(sessions[sellFrom].date),
                    })}
                  </p>
                  <p className="text-sm">
                    <Term id="settlement">{t("event.term_settlement")}</Term>
                  </p>
                  <div className="mt-4 grid gap-2 sm:grid-cols-2">
                    <ChoiceCard
                      name="sell-mode"
                      checked={sellMode === "session"}
                      onChange={() => editSell(setSellMode)("session")}
                    >
                      {t("event.sell_session")}
                    </ChoiceCard>
                    <ChoiceCard
                      name="sell-mode"
                      checked={sellMode === "hold"}
                      onChange={() => editSell(setSellMode)("hold")}
                      hint={t("event.sell_hold_hint")}
                    >
                      {t("event.sell_hold")}
                    </ChoiceCard>
                  </div>

                  {sellMode === "session" && (
                    <>
                      <fieldset className="mt-5">
                        <legend className="font-medium">
                          {t("event.sell_session")}
                        </legend>
                        <div className="mt-2 flex flex-wrap gap-2">
                          {sellSessions.map((s) => (
                            <ChoiceChip
                              key={s.date}
                              name="sell-date"
                              checked={sellDate === s.date}
                              onChange={() => editSell(setSellDate)(s.date)}
                            >
                              {formatDate(s.date)}
                            </ChoiceChip>
                          ))}
                        </div>
                      </fieldset>
                      {sellSession && (
                        <>
                          <p className="mt-4 rounded-control bg-sunken px-4 py-3 text-sm tabular-nums">
                            {t("event.sell_band", {
                              date: formatDate(sellSession.date),
                              reference: formatVnd(sellSession.reference),
                              ceiling: formatVnd(sellSession.ceiling),
                              floor: formatVnd(sellSession.floor),
                            })}
                          </p>
                          <fieldset className="mt-5">
                            <legend className="font-medium">
                              {t("event.sell_type")}
                            </legend>
                            <div className="mt-2 grid gap-2 sm:grid-cols-2">
                              {(["ATC", "LO"] as const).map((type) => (
                                <ChoiceCard
                                  key={type}
                                  name="sell-type"
                                  checked={sellType === type}
                                  onChange={() => editSell(setSellType)(type)}
                                  hint={t(
                                    `glossary.${type.toLowerCase()}.body`,
                                  )}
                                >
                                  {t(`event.type_${type}`)}
                                </ChoiceCard>
                              ))}
                            </div>
                          </fieldset>
                          {sellType === "LO" && (
                            <AmountInput
                              id="sell-price"
                              label={t("event.sell_price")}
                              value={sellPriceInput}
                              onChange={editSell(setSellPriceInput)}
                              hint={t("event.price_hint", {
                                floor: formatVnd(sellSession.floor),
                                ceiling: formatVnd(sellSession.ceiling),
                              })}
                              invalid={sellError || null}
                            />
                          )}
                        </>
                      )}
                    </>
                  )}
                </Card>
                <StickyActions>
                  <Button size="lg" disabled={!sellReady} onClick={enterResult}>
                    {t("event.see_result")}
                    <ArrowRight aria-hidden />
                  </Button>
                </StickyActions>
              </>
            )}

            {stage === "result" && historical && budget !== null && (
              <>
                {resultConcept && <ConceptCard concept={resultConcept} />}
                {choice === "buy" && autoSell && (
                  <Card tone="sunken">
                    <h2 className="flex items-center gap-2 font-semibold">
                      <Info aria-hidden className="size-5" />
                      {t("event.auto_title")}
                    </h2>
                    <ul className="mt-2 list-disc space-y-1 pl-5">
                      {simple && (
                        <li>
                          <GlossaryText
                            text={t("event.auto_buy", {
                              date: formatDate(buySession.date),
                            })}
                          />
                        </li>
                      )}
                      {historical.buy?.filled && (
                        <li>
                          <GlossaryText
                            text={t("event.auto_sell", {
                              date: formatDate(lastSession.date),
                            })}
                          />
                        </li>
                      )}
                    </ul>
                  </Card>
                )}
                <div data-tour="event-result">
                  <Result
                    event={event}
                    market={market}
                    order={finalOrder}
                    budget={budget}
                    historical={historical}
                  />
                </div>
                <div data-tour="event-reason">
                  <ReasonForm
                    reasons={event.reasons}
                    presetId={presetId}
                    setPresetId={editReason(setPresetId)}
                    reasonText={reasonText}
                    setReasonText={editReason(setReasonText)}
                    tooLong={reasonTooLong}
                    max={reasonMax}
                  />
                </div>
                {requestError && <Alert tone="warning">{requestError}</Alert>}
                <StickyActions>
                  <Button
                    size="lg"
                    disabled={!hasReason || reasonTooLong || sending}
                    onClick={() =>
                      reflection ? go("reflect") : ask("reflect")
                    }
                  >
                    <Sparkles aria-hidden />
                    {t("practice.get_reflection")}
                  </Button>
                </StickyActions>
                <div
                  data-tour="event-lesson"
                  className="flex flex-col gap-3 rounded-card bg-sunken p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <p className="text-muted-foreground">
                    {t("practice.lesson_hint")}
                  </p>
                  <Button
                    variant="outline"
                    className="shrink-0"
                    disabled={sending}
                    onClick={() => ask("lesson")}
                  >
                    <BookOpen aria-hidden />
                    {t("lesson.open")}
                  </Button>
                </div>
              </>
            )}

            {stage === "reflect" && reflection?.reflection && (
              <>
                {reasonShown && (
                  <Card tone="outline">
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
                      <div>
                        <h2 className="text-sm text-muted-foreground">
                          {t("practice.your_reason")}
                        </h2>
                        <p className="mt-1 font-medium">
                          {t("common.quote", { text: reasonShown })}
                        </p>
                      </div>
                      <Button
                        variant="ghost"
                        className="shrink-0 self-start"
                        onClick={() => go("result")}
                      >
                        <PenLine aria-hidden />
                        {t("practice.edit_reason")}
                      </Button>
                    </div>
                  </Card>
                )}
                <div data-tour="event-reflection">
                  <ReflectionBlock response={reflection} />
                </div>
                <Section
                  title={t("practice.next_title")}
                  className="mt-8"
                  tour="event-next"
                >
                  {requestError && (
                    <div className="mb-3">
                      <Alert tone="warning">{requestError}</Alert>
                    </div>
                  )}
                  <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
                    <Button
                      size="lg"
                      disabled={sending}
                      onClick={() => ask("lesson")}
                    >
                      <BookOpen aria-hidden />
                      {t("lesson.open")}
                    </Button>
                    <ButtonLink
                      size="lg"
                      variant="outline"
                      href={href({ name: "path" })}
                    >
                      {t("practice.back_path")}
                    </ButtonLink>
                  </div>
                </Section>
              </>
            )}
          </div>
        </div>
      </div>

      <ConsentSheet
        open={consentFor !== null}
        onDone={(accepted) => {
          const pending = consentFor;
          setConsentFor(null);
          if (pending === "lesson") createLesson(accepted);
          else requestReflection(accepted);
        }}
      />
    </Page>
  );
}

function orderText(order: Order): string {
  const type = t(`event.type_${order.buy.type}`);
  return order.buy.type === "LO"
    ? t("event.order_summary_price", {
        shares: order.shares,
        type,
        price: formatVnd(order.buy.price_vnd!),
      })
    : t("event.order_summary", { shares: order.shares, type });
}

/** What the user decided, above the later steps. */
function OrderRecap({
  choice,
  order,
  budget,
  onEdit,
}: {
  choice: Choice;
  order: Order | null;
  budget: number;
  onEdit: () => void;
}) {
  return (
    <Card tone="outline">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
        <div>
          <h2 className="text-sm text-muted-foreground">
            {t("event.your_order")}
          </h2>
          <p className="mt-1 flex items-center gap-2 font-semibold [&_svg]:size-5">
            {CHOICE_ICON[choice]}
            {choice === "buy" && order
              ? orderText(order)
              : t(`practice.choice_${choice}`)}
          </p>
          <p className="mt-1 text-sm text-muted-foreground tabular-nums">
            {t("practice.decision_budget", { amount: formatVnd(budget) })}
          </p>
        </div>
        <Button
          variant="ghost"
          className="shrink-0 self-start"
          onClick={onEdit}
        >
          <PenLine aria-hidden />
          {t("event.edit_order")}
        </Button>
      </div>
    </Card>
  );
}

/** Why the buy filled or not, from the session's open, high and low (F10). */
function buyNote(
  order: Order,
  session: Session,
  fill: NonNullable<Historical["buy"]>,
): string {
  if (!fill.filled)
    return session.low === session.ceiling
      ? t("event.locked_ceiling", { date: formatDate(session.date) })
      : t("event.not_filled", {
          date: formatDate(session.date),
          low: formatVnd(session.low),
          price: formatVnd(order.buy.price_vnd ?? 0),
        });
  const why =
    order.buy.type === "ATO"
      ? t("event.buy_why_ato", { open: formatVnd(session.open) })
      : (order.buy.price_vnd ?? 0) >= session.open
        ? t("event.buy_why_open", { open: formatVnd(session.open) })
        : t("event.buy_why_limit", {
            open: formatVnd(session.open),
            low: formatVnd(session.low),
          });
  return `${t("event.buy_filled", {
    shares: order.shares,
    price: formatVnd(fill.price_vnd ?? 0),
    date: formatDate(fill.date),
  })} ${why}`;
}

function BuyFillNote({
  order,
  session,
  fill,
}: {
  order: Order;
  session: Session;
  fill: NonNullable<Historical["buy"]>;
}) {
  return (
    <p className="flex gap-2 rounded-card bg-sunken p-4">
      <Info aria-hidden className="mt-0.5 size-5 shrink-0" />
      <span>
        <GlossaryText text={buyNote(order, session, fill)} />
      </span>
    </p>
  );
}

/** Why the sell filled or not; an unsold position is valued at the last close. */
function sellNotes(
  order: Order,
  sessions: Session[],
  sell: NonNullable<Historical["sell"]>,
): string[] {
  const notes: string[] = [];
  const requested = order.sell;
  if (requested) {
    const session = sessions.find((s) => s.date === requested.date)!;
    if (sell.filled)
      notes.push(
        `${t("event.sell_filled", {
          price: formatVnd(sell.price_vnd ?? 0),
          date: formatDate(session.date),
        })} ${
          requested.type === "ATC"
            ? t("event.sell_why_atc")
            : (requested.price_vnd ?? 0) <= session.open
              ? t("event.sell_why_open", { open: formatVnd(session.open) })
              : t("event.sell_why_limit", { high: formatVnd(session.high) })
        }`,
      );
    else
      notes.push(
        session.high === session.floor
          ? t("event.locked_floor", { date: formatDate(session.date) })
          : t("event.sell_not_filled", {
              date: formatDate(session.date),
              high: formatVnd(session.high),
            }),
      );
  }
  if (sell.estimate)
    notes.push(
      t("event.mark_note", {
        date: formatDate(sell.estimate.date),
        price: formatVnd(sell.estimate.price_vnd),
      }),
    );
  return notes;
}

function Result({
  event,
  market,
  order,
  budget,
  historical,
}: {
  event: EventDetail;
  market: EventMarket;
  order: Order | null;
  budget: number;
  historical: Historical;
}) {
  const sessions = market.sessions;
  const buySession = sessions[buySessionIndex(market)];
  const bought = historical.buy?.filled ? historical.buy : null;
  const sell = historical.sell;
  const markers: Marker[] = [
    { kind: "decision", date: sessions[market.before].date },
  ];
  if (bought) {
    markers.push({
      kind: "buy",
      date: bought.date,
      price: bought.price_vnd ?? undefined,
    });
    markers.push({
      kind: "settle",
      date: sessions[firstSellIndex(market)].date,
    });
    if (sell?.filled && sell.date)
      markers.push({
        kind: "sell",
        date: sell.date,
        price: sell.price_vnd ?? undefined,
      });
  }

  const soldPrice = sell?.filled ? sell.price_vnd : sell?.estimate?.price_vnd;
  const levels: Level[] = [];
  if (bought?.price_vnd)
    levels.push({
      price: bought.price_vnd,
      label: t("chart.level_buy", { price: formatVnd(bought.price_vnd) }),
    });
  if (bought && soldPrice != null)
    levels.push({
      price: soldPrice,
      label: t(sell?.filled ? "chart.level_sell" : "chart.level_estimate", {
        price: formatVnd(soldPrice),
      }),
    });
  const rows: [string, string][] =
    bought && order && soldPrice != null
      ? [
          ["m_budget", formatVnd(budget)],
          ["m_shares", String(order.shares)],
          ["m_buy_price", formatVnd(bought.price_vnd ?? 0)],
          ["m_buy_value", formatVnd(order.shares * (bought.price_vnd ?? 0))],
          ["m_buy_fee", formatVnd(historical.buy_fee)],
          [
            sell?.filled ? "m_sell_price" : "m_sell_price_estimate",
            formatVnd(soldPrice),
          ],
          ["m_sell_value", formatVnd(order.shares * soldPrice)],
          ["m_sell_fee", formatVnd(historical.sell_fee)],
          ["m_sell_tax", formatVnd(historical.sell_tax)],
        ]
      : [];

  return (
    <>
      {order && historical.buy && (
        <BuyFillNote order={order} session={buySession} fill={historical.buy} />
      )}
      {order && sell && (
        <div className="space-y-2">
          {sellNotes(order, sessions, sell).map((note) => (
            <p key={note} className="flex gap-2 rounded-card bg-sunken p-4">
              <Info aria-hidden className="mt-0.5 size-5 shrink-0" />
              <span>
                <GlossaryText text={note} />
              </span>
            </p>
          ))}
        </div>
      )}

      <Section title={t("event.chart_full")}>
        <Card>
          <PriceChart
            sessions={sessions}
            ticker={event.company.ticker}
            mode="ohlc"
            markers={markers}
            levels={levels}
            index={
              event.index
                ? {
                    name: event.index.name,
                    closes: event.index.closes,
                    base: sessions[market.before].date,
                  }
                : undefined
            }
          />
        </Card>
      </Section>

      <Section title={t("event.money_title")}>
        <Card>
          {rows.length > 0 ? (
            <dl className="divide-y divide-border">
              {rows.map(([key, value]) => (
                <div
                  key={key}
                  className="flex justify-between gap-4 py-2.5 first:pt-0"
                >
                  <dt className="text-muted-foreground">{t(`event.${key}`)}</dt>
                  <dd className="font-medium tabular-nums">{value}</dd>
                </div>
              ))}
              <div className="flex justify-between gap-4 py-3">
                <dt className="font-semibold">{t("event.m_cash_end")}</dt>
                <dd className="font-display text-xl font-bold tabular-nums">
                  {formatVnd(historical.cash_end)}
                </dd>
              </div>
              <div className="flex justify-between gap-4 pt-3">
                <dt className="font-semibold">{t("event.m_profit")}</dt>
                <dd className="text-right tabular-nums">
                  <span className="block font-display text-xl font-bold">
                    {signed(formatVnd(historical.profit), historical.profit)}
                  </span>
                  <span className="text-sm text-muted-foreground">
                    {t("event.profit_pct", {
                      pct: signed(
                        formatPct(historical.profit_pct),
                        historical.profit_pct,
                      ),
                    })}
                  </span>
                </dd>
              </div>
            </dl>
          ) : (
            <p>{t("event.no_order", { budget: formatVnd(budget) })}</p>
          )}
          {historical.index_change_pct != null && event.index && (
            <p className="mt-4 border-t border-border pt-4 text-muted-foreground">
              {t("event.index_change", {
                index: event.index.name,
                pct: signed(
                  formatPct(historical.index_change_pct),
                  historical.index_change_pct,
                ),
              })}
            </p>
          )}
          {rows.length > 0 && (
            <p className="mt-3 text-sm text-muted-foreground">
              <GlossaryText
                text={t("event.fee_note", {
                  broker: bpText(market.brokerBp),
                  tax: bpText(market.sellTaxBp),
                })}
              />
            </p>
          )}
          <p className="mt-4 flex gap-2 rounded-control bg-sunken p-3 text-sm">
            <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
            <span>
              <GlossaryText
                text={t(
                  event.fictional
                    ? "event.fictional_sim_note"
                    : "event.sim_note",
                )}
              />
            </span>
          </p>
        </Card>
      </Section>

      <Section title={t("event.what_happened")}>
        <Card>
          <CitedSentences sentences={event.outcome} sources={event.sources} />
          <p className="mt-5 flex gap-2 rounded-control bg-sunken p-3 text-sm">
            <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
            <span>
              <GlossaryText
                text={t(
                  event.fictional ? "event.fictional_note" : "event.historical",
                )}
              />
            </span>
          </p>
        </Card>
      </Section>
    </>
  );
}

function ReasonForm({
  reasons,
  presetId,
  setPresetId,
  reasonText,
  setReasonText,
  tooLong,
  max,
}: {
  reasons: EventDetail["reasons"];
  presetId: string | null;
  setPresetId: (id: string | null) => void;
  reasonText: string;
  setReasonText: (text: string) => void;
  tooLong: boolean;
  max: number;
}) {
  return (
    <Section
      title={t("practice.reason_title")}
      description={t("practice.reason_hint")}
    >
      <Card>
        <div className="grid gap-2">
          {reasons.map((reason) => (
            <ChoiceCard
              key={reason.id}
              name="reason"
              checked={presetId === reason.id}
              onChange={() => {
                setPresetId(reason.id);
                setReasonText("");
              }}
            >
              {reason.text}
            </ChoiceCard>
          ))}
        </div>
        <label htmlFor="reason-custom" className="mt-5 block font-medium">
          {t("practice.reason_custom")}
        </label>
        <textarea
          id="reason-custom"
          value={reasonText}
          rows={3}
          onChange={(e) => {
            setReasonText(e.target.value);
            if (e.target.value.trim()) setPresetId(null);
          }}
          aria-describedby="reason-counter"
          className="mt-1.5 w-full rounded-control border border-border-strong bg-surface p-4 text-base"
        />
        <p
          id="reason-counter"
          className="text-right text-sm text-muted-foreground tabular-nums"
        >
          {t("practice.reason_counter", {
            n: [...reasonText.trim()].length,
            max: max.toLocaleString("de-DE"),
          })}
        </p>
        {tooLong && (
          <p className="text-sm text-danger">
            {t("practice.reason_too_long", {
              max: max.toLocaleString("de-DE"),
            })}
          </p>
        )}
      </Card>
    </Section>
  );
}
