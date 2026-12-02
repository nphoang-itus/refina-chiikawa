import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronDown,
  Coins,
  FileText,
  Hand,
  Hourglass,
  Info,
  MessagesSquare,
  PenLine,
  Sparkles,
} from "lucide-react";
import {
  ApiFailure,
  api,
  type PracticeRequest,
  type PracticeResponse,
  type Scenario,
  type ScenariosResponse,
} from "@/api/client";
import { useAppConfig } from "@/api/config";
import { ConsentSheet } from "@/components/ConsentSheet";
import { Peep, PeepAvatar, avatarFor, type PeepName } from "@/components/Peep";
import { Page, Section, StickyActions } from "@/components/Page";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChoiceCard, ChoiceChip } from "@/components/ui/choice";
import { HorizontalStepper, type StepStatus } from "@/components/ui/stepper";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatPct, formatRate, formatVnd, parseVnd } from "@/lib/format";
import { consequences, presetAllocation, type Consequences } from "@/lib/maths";
import { href } from "@/lib/router";
import {
  finishedOtherScenario,
  getConsent,
  markScenarioFinished,
} from "@/state/session";

type Choice = Exclude<PracticeRequest["choice"], "buy">;
type AllocationMode = "25" | "100" | "custom";

const CHOICE_ICON: Record<Choice, ReactNode> = {
  wait: <Hourglass />,
  decline: <Hand />,
  allocate: <Coins />,
};

export function Practice({ id }: { id: string | null }) {
  const { data, error } = useAppConfig();
  if (error) {
    return (
      <Page title={t("home.practice")} flow="practice">
        <Alert tone="warning">{error}</Alert>
      </Page>
    );
  }
  if (!data) {
    return (
      <Page title={t("home.practice")} flow="practice">
        <p>{t("common.loading")}</p>
      </Page>
    );
  }
  if (id === null) return <ScenarioList scenarios={data.scenarios} />;
  const scenario = data.scenarios.find((s) => s.id === id);
  if (!scenario) {
    return (
      <Page title={t("home.practice")} flow="practice">
        <Alert tone="warning">{t("practice.not_found")}</Alert>
      </Page>
    );
  }
  return <ScenarioView scenario={scenario} data={data} />;
}

const LIST_TINTS = ["bg-pop-coral", "bg-pop-sky"];
const LIST_PEEPS: PeepName[] = ["peep-10", "peep-63"];

function ScenarioList({ scenarios }: { scenarios: Scenario[] }) {
  return (
    <Page
      width="wide"
      flow="practice"
      title={t("practice.list_title")}
      lead={t("practice.list_intro")}
    >
      <ul className="grid gap-5 md:grid-cols-2">
        {scenarios.map((scenario, index) => (
          <li key={scenario.id}>
            <a
              href={href({ name: "practice", id: scenario.id })}
              className="group flex h-full flex-col rounded-[2rem] bg-surface p-2.5 shadow-card hover:shadow-float motion-safe:transition-shadow"
            >
              <span
                aria-hidden
                className={cn(
                  "relative flex h-44 items-start justify-between overflow-hidden rounded-[1.5rem] p-5",
                  LIST_TINTS[index % LIST_TINTS.length],
                )}
              >
                <span className="grid size-12 place-items-center rounded-2xl bg-surface shadow-card">
                  <MessagesSquare className="size-6" />
                </span>
                <span className="text-5xl font-display font-extrabold text-foreground/20 tabular-nums">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <Peep
                  name={LIST_PEEPS[index % LIST_PEEPS.length]}
                  className="absolute bottom-0 left-1/2 h-40 -translate-x-1/2"
                />
              </span>
              <span className="flex flex-1 flex-col p-4 pt-5">
                <Badge className="self-start">{scenario.label}</Badge>
                <span className="mt-3 flex-1 font-display text-xl font-bold tracking-tight">
                  {scenario.title}
                </span>
                <span className="mt-5 inline-flex items-center gap-2 self-start rounded-full bg-sunken py-1 pr-1 pl-4 font-medium group-hover:bg-accent group-hover:text-accent-foreground motion-safe:transition-colors">
                  {t("practice.open")}
                  <span className="grid size-9 place-items-center rounded-full bg-surface text-foreground">
                    <ArrowUpRight aria-hidden className="size-4" />
                  </span>
                </span>
              </span>
            </a>
          </li>
        ))}
      </ul>
    </Page>
  );
}

function AmountInput({
  id,
  label,
  value,
  onChange,
  invalid,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  invalid: string | null;
}) {
  return (
    <div className="mt-3">
      <label htmlFor={id} className="block font-medium">
        {label}
      </label>
      <input
        id={id}
        inputMode="numeric"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={invalid !== null}
        aria-describedby={invalid ? `${id}-error` : undefined}
        className="mt-1.5 min-h-12 w-full rounded-control border border-border-strong bg-surface px-4 text-base tabular-nums aria-invalid:border-danger"
      />
      {invalid && (
        <p id={`${id}-error`} className="mt-1.5 text-sm text-danger">
          {invalid}
        </p>
      )}
    </div>
  );
}

/** Scenario materials: setup as chat bubbles, authored evidence as documents. */
function Materials({ scenario }: { scenario: Scenario }) {
  return (
    <>
      <Section title={t("practice.setup_title")} icon={<MessagesSquare />}>
        <ul className="space-y-4">
          {scenario.setup.map((item, index) => (
            <li key={index} className="flex gap-3">
              {item.author ? (
                <PeepAvatar
                  name={avatarFor(item.author)}
                  className="mt-0.5 size-10"
                />
              ) : (
                <span aria-hidden className="size-10 shrink-0" />
              )}
              <div className="min-w-0 flex-1">
                {item.author && (
                  <p className="mb-1 ml-1 text-sm font-medium text-muted-foreground">
                    {item.author}
                  </p>
                )}
                <p className="rounded-2xl rounded-tl-sm bg-surface p-4 whitespace-pre-line shadow-card">
                  {item.text}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </Section>
      {scenario.evidence.length > 0 && (
        <Section title={t("practice.evidence_title")} icon={<FileText />}>
          <ul className="space-y-3">
            {scenario.evidence.map((item, index) => (
              <li
                key={index}
                className="rounded-2xl border border-border bg-surface/70 p-4"
              >
                <Badge>{item.label}</Badge>
                <p className="mt-2 font-semibold">{item.title}</p>
                <p className="mt-1 whitespace-pre-line text-muted-foreground">
                  {item.text}
                </p>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </>
  );
}

type Stage = "read" | "decide" | "outcomes" | "reflect";
const STAGES: Stage[] = ["read", "decide", "outcomes", "reflect"];

function ScenarioView({
  scenario,
  data,
}: {
  scenario: Scenario;
  data: ScenariosResponse;
}) {
  const rules = data.budget;
  const [stage, setStage] = useState<Stage>("read");
  // Furthest stage the current answers allow; editing an earlier step lowers it.
  const [reached, setReached] = useState(0);
  const [budgetPreset, setBudgetPreset] = useState<number | "custom">(
    rules.default_vnd,
  );
  const [budgetInput, setBudgetInput] = useState("");
  const [choice, setChoice] = useState<Choice | null>(null);
  const [allocationMode, setAllocationMode] = useState<AllocationMode>("25");
  const [allocationInput, setAllocationInput] = useState("");
  const [presetId, setPresetId] = useState<string | null>(null);
  const [reasonText, setReasonText] = useState("");
  const [reflection, setReflection] = useState<PracticeResponse | null>(null);
  const [reflectionError, setReflectionError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [consentOpen, setConsentOpen] = useState(false);
  const [showTransfer] = useState(() => finishedOtherScenario(scenario.id));
  const stageRef = useRef<HTMLDivElement>(null);
  const firstRender = useRef(true);

  const budget =
    budgetPreset === "custom" ? parseVnd(budgetInput) : budgetPreset;
  const budgetValid =
    budget !== null && budget >= rules.min_vnd && budget <= rules.max_vnd;

  let allocation: number | null = null;
  if (choice === "wait" || choice === "decline") allocation = 0;
  else if (choice === "allocate" && budgetValid) {
    allocation =
      allocationMode === "custom"
        ? parseVnd(allocationInput)
        : presetAllocation(budget, Number(allocationMode));
  }
  const allocationValid =
    allocation !== null &&
    budgetValid &&
    (choice === "allocate"
      ? allocation >= 1 && allocation <= budget
      : allocation === 0);

  const result: Consequences | null = useMemo(
    () =>
      budgetValid && allocationValid && allocation !== null
        ? consequences(
            budget,
            allocation,
            scenario.returns.favourable_bp,
            scenario.returns.adverse_bp,
          )
        : null,
    [budget, budgetValid, allocation, allocationValid, scenario.returns],
  );

  const outcomesShown = stage === "outcomes" || stage === "reflect";
  useEffect(() => {
    if (outcomesShown) markScenarioFinished(scenario.id);
  }, [outcomesShown, scenario.id]);

  // Each new step starts at the top, with focus on it for keyboard and screen reader users.
  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    window.scrollTo({ top: 0 });
    stageRef.current?.focus({ preventScroll: true });
  }, [stage]);

  const go = (next: Stage) => {
    const index = STAGES.indexOf(next);
    setReached((r) => Math.max(r, index));
    setStage(next);
  };

  const customReason = reasonText.trim();
  const reasonTooLong = [...customReason].length > data.client.reason_max_chars;
  const hasReason = presetId !== null || customReason.length > 0;

  // Any change clears the previous reflection (F2 step 5); a changed decision
  // must be confirmed again before its outcomes show.
  const edit =
    (cap: number) =>
    <T,>(set: (v: T) => void) =>
    (value: T) => {
      set(value);
      setReflection(null);
      setReflectionError(null);
      setReached((r) => Math.min(r, cap));
    };
  const editDecision = edit(STAGES.indexOf("decide"));
  const editReason = edit(STAGES.indexOf("outcomes"));

  const request = (aiConsent: boolean) => {
    if (!result || !choice || allocation === null || budget === null) return;
    const body: PracticeRequest = {
      scenario_id: scenario.id,
      choice,
      virtual_budget_vnd: budget,
      allocation_vnd: allocation,
      reason:
        presetId !== null ? { preset_id: presetId } : { text: customReason },
      ai_consent: aiConsent,
    };
    setSending(true);
    setReflectionError(null);
    api
      .practice(body)
      .then(
        (response) => {
          setReflection(response);
          go("reflect");
        },
        (error: unknown) =>
          setReflectionError(
            error instanceof ApiFailure
              ? error.message
              : t("error.request_failed"),
          ),
      )
      .finally(() => setSending(false));
  };

  const getReflection = () => {
    if (reflection) return go("reflect");
    const consent = getConsent();
    if (consent === "unknown") setConsentOpen(true);
    else request(consent === "accepted");
  };

  const stageIndex = STAGES.indexOf(stage);
  const steps = STAGES.map((key, index) => ({
    key,
    label: t(`practice.step_${key}`),
    status: (index === stageIndex
      ? "active"
      : index <= reached
        ? "done"
        : "waiting") as StepStatus,
    onSelect:
      index <= reached && index !== stageIndex ? () => go(key) : undefined,
  }));

  const serverConsequences = reflection?.consequences;
  const shown =
    serverConsequences && "favourable" in serverConsequences
      ? serverConsequences
      : undefined;
  const reasonShown =
    presetId !== null
      ? scenario.reasons.find((r) => r.id === presetId)?.text
      : customReason;

  return (
    <Page
      width="wide"
      flow="practice"
      eyebrow={<Badge>{scenario.label}</Badge>}
      title={scenario.title}
    >
      <div className="lg:grid lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:gap-10">
        {/* Scenario materials: stay in view on desktop through every step. */}
        <aside
          className={cn(
            "lg:sticky lg:top-24 lg:self-start",
            stage !== "read" && "hidden lg:block",
          )}
        >
          <div
            tabIndex={0}
            aria-label={t("practice.setup_title")}
            className="rounded-card bg-sunken/70 p-4 sm:p-6 lg:max-h-[calc(100dvh-8rem)] lg:overflow-y-auto"
          >
            <Materials scenario={scenario} />
            {/* Fade hinting that the panel scrolls; in flow at the end, so it never hides the last line. */}
            <div
              aria-hidden
              className="pointer-events-none sticky -bottom-6 -mx-6 -mb-6 hidden h-20 bg-linear-to-t from-sunken to-transparent lg:block"
            />
          </div>
        </aside>

        <div className="mt-8 lg:mt-0">
          <Card className="sticky top-16 z-10 py-3 sm:py-3 lg:top-24">
            <HorizontalStepper steps={steps} label={t("practice.progress")} />
          </Card>

          {stage !== "read" && (
            <details className="group mt-4 rounded-card bg-sunken/70 lg:hidden">
              <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-2 px-4 font-medium">
                <span className="flex items-center gap-2">
                  <MessagesSquare aria-hidden className="size-5" />
                  {t("practice.review_materials")}
                </span>
                <ChevronDown
                  aria-hidden
                  className="size-5 group-open:rotate-180"
                />
              </summary>
              <div className="px-4 pb-4">
                <Materials scenario={scenario} />
              </div>
            </details>
          )}

          <div
            ref={stageRef}
            tabIndex={-1}
            aria-label={t(`practice.step_${stage}`)}
            className="mt-4 focus:outline-none"
          >
            {stage === "read" && (
              <Card>
                <h2 className="flex items-center gap-2 text-lg font-semibold">
                  <BookOpen aria-hidden className="size-5" />
                  {t("practice.step_read")}
                </h2>
                <p className="mt-2 text-muted-foreground">
                  {t("practice.read_hint")}
                </p>
                <StickyActions>
                  <Button size="lg" onClick={() => go("decide")}>
                    {t("practice.start_decide")}
                    <ArrowRight aria-hidden />
                  </Button>
                </StickyActions>
              </Card>
            )}

            {stage === "decide" && (
              <div className="space-y-4">
                <Card>
                  <h2 className="text-lg font-semibold">
                    {t("practice.budget_title")}
                  </h2>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {rules.presets_vnd.map((preset) => (
                      <ChoiceChip
                        key={preset}
                        name="budget"
                        checked={budgetPreset === preset}
                        onChange={() => editDecision(setBudgetPreset)(preset)}
                      >
                        {formatVnd(preset)}
                      </ChoiceChip>
                    ))}
                    <ChoiceChip
                      name="budget"
                      checked={budgetPreset === "custom"}
                      onChange={() => editDecision(setBudgetPreset)("custom")}
                    >
                      {t("practice.budget_custom")}
                    </ChoiceChip>
                  </div>
                  {budgetPreset === "custom" && (
                    <AmountInput
                      id="budget-custom"
                      label={t("practice.budget_custom")}
                      value={budgetInput}
                      onChange={editDecision(setBudgetInput)}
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

                <Card>
                  <h2 className="text-lg font-semibold">
                    {t("practice.choice_title")}
                  </h2>
                  <div className="mt-3 grid gap-2">
                    {(["wait", "decline", "allocate"] as const).map((value) => (
                      <ChoiceCard
                        key={value}
                        name="choice"
                        icon={CHOICE_ICON[value]}
                        checked={choice === value}
                        onChange={() => editDecision(setChoice)(value)}
                      >
                        {t(`practice.choice_${value}`)}
                      </ChoiceCard>
                    ))}
                  </div>
                  {choice === "allocate" && budgetValid && (
                    <div className="mt-5 border-t border-border pt-5">
                      <h3 className="font-semibold">
                        {t("practice.allocation_title")}
                      </h3>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {(["25", "100", "custom"] as const).map((mode) => (
                          <ChoiceChip
                            key={mode}
                            name="allocation"
                            checked={allocationMode === mode}
                            onChange={() =>
                              editDecision(setAllocationMode)(mode)
                            }
                          >
                            {mode === "custom"
                              ? t("practice.allocation_custom")
                              : `${t(`practice.allocation_${mode}`)} · ${formatVnd(
                                  presetAllocation(budget, Number(mode)),
                                )}`}
                          </ChoiceChip>
                        ))}
                      </div>
                      {allocationMode === "custom" && (
                        <AmountInput
                          id="allocation-custom"
                          label={t("practice.allocation_custom")}
                          value={allocationInput}
                          onChange={editDecision(setAllocationInput)}
                          invalid={
                            allocationInput && !allocationValid
                              ? t("practice.allocation_invalid", {
                                  max: formatVnd(budget),
                                })
                              : null
                          }
                        />
                      )}
                    </div>
                  )}
                  <StickyActions>
                    <Button
                      size="lg"
                      disabled={result === null}
                      onClick={() => go("outcomes")}
                    >
                      {t("practice.show_outcomes")}
                      <ArrowRight aria-hidden />
                    </Button>
                  </StickyActions>
                </Card>
              </div>
            )}

            {outcomesShown && result && budget !== null && choice && (
              <DecisionRecap
                choice={choice}
                budget={budget}
                allocation={allocation ?? 0}
                onEdit={() => go("decide")}
              />
            )}

            {stage === "outcomes" && result && budget !== null && (
              <>
                <Section
                  title={t("practice.consequences_title")}
                  description={
                    allocation === 0
                      ? t("practice.no_exposure")
                      : t("practice.allocation_pct", {
                          pct: formatPct(
                            shown?.allocation_pct ?? result.allocationPct,
                          ),
                        })
                  }
                  className="mt-6"
                >
                  {/* Both outcomes: same element, same style, always together. */}
                  <div className="rounded-card bg-tint-lavender p-2.5">
                    <div className="grid gap-2.5 sm:grid-cols-2">
                      {(["favourable", "adverse"] as const).map((side) => {
                        const local = result[side];
                        const server = shown?.[side];
                        return (
                          <div
                            key={side}
                            data-outcome={side}
                            className="rounded-[1.25rem] bg-surface p-5"
                          >
                            <h3 className="font-semibold">
                              {t(`practice.${side}`, {
                                rate: formatRate(
                                  scenario.returns[`${side}_bp`],
                                ),
                              })}
                            </h3>
                            <dl className="mt-4">
                              <dt className="text-sm text-muted-foreground">
                                {t("practice.total")}
                              </dt>
                              <dd className="font-display text-2xl font-bold tracking-tight tabular-nums sm:text-3xl">
                                {formatVnd(server?.total_vnd ?? local.totalVnd)}
                              </dd>
                              <dt className="mt-3 text-sm text-muted-foreground">
                                {t("practice.allocated")}
                              </dt>
                              <dd className="font-medium tabular-nums">
                                {formatVnd(
                                  server?.allocated_vnd ?? local.allocatedVnd,
                                )}
                              </dd>
                            </dl>
                          </div>
                        );
                      })}
                    </div>
                    <p className="flex gap-2 px-3 pt-3 pb-1.5 text-sm">
                      <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
                      {t("practice.simulation_note")}
                    </p>
                  </div>
                </Section>

                {showTransfer && <TransferQuestion scenario={scenario} />}

                <Section
                  title={t("practice.reason_title")}
                  description={t("practice.reason_hint")}
                >
                  <Card>
                    <div className="grid gap-2">
                      {scenario.reasons.map((reason) => (
                        <ChoiceCard
                          key={reason.id}
                          name="reason"
                          checked={presetId === reason.id}
                          onChange={() => {
                            editReason(setPresetId)(reason.id);
                            setReasonText("");
                          }}
                        >
                          {reason.text}
                        </ChoiceCard>
                      ))}
                    </div>
                    <label
                      htmlFor="reason-custom"
                      className="mt-5 block font-medium"
                    >
                      {t("practice.reason_custom")}
                    </label>
                    <textarea
                      id="reason-custom"
                      value={reasonText}
                      rows={3}
                      onChange={(e) => {
                        editReason(setReasonText)(e.target.value);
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
                        n: [...customReason].length,
                        max: data.client.reason_max_chars.toLocaleString(
                          "de-DE",
                        ),
                      })}
                    </p>
                    {reasonTooLong && (
                      <p className="text-sm text-danger">
                        {t("practice.reason_too_long", {
                          max: data.client.reason_max_chars.toLocaleString(
                            "de-DE",
                          ),
                        })}
                      </p>
                    )}
                    {reflectionError && (
                      <div className="mt-3">
                        <Alert tone="warning">{reflectionError}</Alert>
                      </div>
                    )}
                    <StickyActions>
                      <Button
                        size="lg"
                        disabled={!hasReason || reasonTooLong || sending}
                        onClick={getReflection}
                      >
                        <Sparkles aria-hidden />
                        {t("practice.get_reflection")}
                      </Button>
                    </StickyActions>
                  </Card>
                </Section>
              </>
            )}

            {stage === "reflect" && reflection?.reflection && (
              <>
                {reasonShown && (
                  <Card tone="outline" className="mt-4">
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
                        onClick={() => go("outcomes")}
                      >
                        <PenLine aria-hidden />
                        {t("practice.edit_reason")}
                      </Button>
                    </div>
                  </Card>
                )}
                <ReflectionBlock response={reflection} />
                <div className="mt-8 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
                  {data.scenarios
                    .filter((other) => other.id !== scenario.id)
                    .map((other) => (
                      <ButtonLink
                        key={other.id}
                        variant="outline"
                        href={href({ name: "practice", id: other.id })}
                      >
                        {t("practice.other_scenario")}
                        <ArrowUpRight aria-hidden />
                      </ButtonLink>
                    ))}
                  <ButtonLink variant="ghost" href={href({ name: "home" })}>
                    {t("common.back_home")}
                  </ButtonLink>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      <ConsentSheet
        open={consentOpen}
        onDone={(accepted) => {
          setConsentOpen(false);
          request(accepted);
        }}
      />
    </Page>
  );
}

/** What the user decided, shown above the outcomes and the reflection. */
function DecisionRecap({
  choice,
  budget,
  allocation,
  onEdit,
}: {
  choice: Choice;
  budget: number;
  allocation: number;
  onEdit: () => void;
}) {
  return (
    <Card tone="outline">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
        <div>
          <h2 className="text-sm text-muted-foreground">
            {t("practice.your_decision")}
          </h2>
          <p className="mt-1 flex items-center gap-2 font-semibold [&_svg]:size-5">
            {CHOICE_ICON[choice]}
            {t(`practice.choice_${choice}`)}
          </p>
          <p className="mt-1 text-sm text-muted-foreground tabular-nums">
            {t("practice.decision_budget", { amount: formatVnd(budget) })}
            {choice === "allocate" &&
              ` · ${t("practice.decision_allocated", { amount: formatVnd(allocation) })}`}
          </p>
        </div>
        <Button
          variant="ghost"
          className="shrink-0 self-start"
          onClick={onEdit}
        >
          <PenLine aria-hidden />
          {t("practice.edit_decision")}
        </Button>
      </div>
    </Card>
  );
}

function ReflectionBlock({ response }: { response: PracticeResponse }) {
  const reflection = response.reflection;
  if (!reflection) return null;
  const label =
    response.reflection_mode === "curated"
      ? response.fallback_reason === "ai_unavailable"
        ? t("practice.curated_ai_down")
        : t("practice.curated")
      : null;
  return (
    <div
      className="mt-4 rounded-card bg-tint-butter/70 p-5 sm:p-6"
      aria-live="polite"
    >
      <h3 className="flex items-center gap-2 font-semibold">
        <Sparkles aria-hidden className="size-5" />
        {t("practice.reflection_title")}
      </h3>
      {label && <p className="mt-1 text-sm text-muted-foreground">{label}</p>}
      {reflection.span && (
        <p className="mt-3">
          <mark className="rounded bg-surface px-1.5 py-0.5 text-foreground">
            {t("common.quote", { text: reflection.span })}
          </mark>
        </p>
      )}
      <p className="mt-3">{reflection.text}</p>
      <p className="mt-3 text-lg font-semibold">{reflection.question}</p>
      <p className="mt-4 text-sm text-muted-foreground">
        {t("practice.change_hint")}
      </p>
    </div>
  );
}

function TransferQuestion({ scenario }: { scenario: Scenario }) {
  const [answered, setAnswered] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const transfer = scenario.transfer;
  if (transfer === null) return null; // later lessons have no transfer question (P7.18)
  return (
    <Section title={t("transfer.title")}>
      <Card>
        <p className="font-medium">{transfer.prompt}</p>
        {!done && (
          <div className="mt-3 grid gap-2">
            {transfer.options.map((option) => (
              <ChoiceCard
                key={option.id}
                name="transfer"
                checked={answered === option.id}
                onChange={() => {
                  setAnswered(option.id);
                  setDone(true);
                }}
              >
                {option.text}
              </ChoiceCard>
            ))}
            <Button variant="ghost" onClick={() => setDone(true)}>
              {t("transfer.skip")}
            </Button>
          </div>
        )}
        {done && (
          <div className="mt-3 rounded-control bg-sunken p-4">
            <h3 className="font-semibold">{t("transfer.unknowns_title")}</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              {transfer.unknowns.map((unknown, index) => (
                <li key={index}>{unknown}</li>
              ))}
            </ul>
            <p className="mt-2 text-sm text-muted-foreground">
              {t("transfer.not_scored")}
            </p>
          </div>
        )}
      </Card>
    </Section>
  );
}
