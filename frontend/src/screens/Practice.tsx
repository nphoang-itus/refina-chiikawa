import { useEffect, useMemo, useState } from "react";
import {
  ApiFailure,
  api,
  type PracticeRequest,
  type PracticeResponse,
  type Scenario,
  type ScenariosResponse,
} from "@/api/client";
import { ConsentSheet } from "@/components/ConsentSheet";
import { Page, Section } from "@/components/Page";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatPct, formatRate, formatVnd, parseVnd } from "@/lib/format";
import { MAX_REASON_CHARS } from "@/lib/limits";
import { consequences, presetAllocation, type Consequences } from "@/lib/maths";
import { href } from "@/lib/router";
import {
  finishedOtherScenario,
  getConsent,
  markScenarioFinished,
} from "@/state/session";

type Choice = PracticeRequest["choice"];
type AllocationMode = "25" | "100" | "custom";

/** Scenarios are fetched once per page session. */
let cached: Promise<ScenariosResponse> | null = null;
function loadScenarios(): Promise<ScenariosResponse> {
  cached ??= api.scenarios().catch((error: unknown) => {
    cached = null;
    throw error;
  });
  return cached;
}

function useScenarios() {
  const [data, setData] = useState<ScenariosResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    loadScenarios().then(setData, (e: unknown) =>
      setError(e instanceof Error ? e.message : t("error.request_failed")),
    );
  }, []);
  return { data, error };
}

export function Practice({ id }: { id: string | null }) {
  const { data, error } = useScenarios();
  if (error) {
    return (
      <Page title={t("home.practice")}>
        <Alert tone="warning">{error}</Alert>
      </Page>
    );
  }
  if (!data) {
    return (
      <Page title={t("home.practice")}>
        <p>{t("common.loading")}</p>
      </Page>
    );
  }
  if (id === null) return <ScenarioList scenarios={data.scenarios} />;
  const scenario = data.scenarios.find((s) => s.id === id);
  if (!scenario) {
    return (
      <Page title={t("home.practice")}>
        <Alert tone="warning">{t("practice.not_found")}</Alert>
      </Page>
    );
  }
  return <ScenarioView scenario={scenario} data={data} />;
}

function ScenarioList({ scenarios }: { scenarios: Scenario[] }) {
  return (
    <Page title={t("practice.list_title")}>
      <p>{t("practice.list_intro")}</p>
      <ul className="mt-4 space-y-3">
        {scenarios.map((scenario) => (
          <li key={scenario.id}>
            <a
              href={href({ name: "practice", id: scenario.id })}
              className="block min-h-11 rounded-lg border border-border p-4 hover:bg-muted"
            >
              <span className="block text-sm text-muted-foreground">
                {scenario.label}
              </span>
              <span className="text-lg font-semibold">{scenario.title}</span>
            </a>
          </li>
        ))}
      </ul>
    </Page>
  );
}

function Option({
  name,
  checked,
  onChange,
  children,
}: {
  name: string;
  checked: boolean;
  onChange: () => void;
  children: string;
}) {
  return (
    <label
      className={cn(
        "flex min-h-11 cursor-pointer items-center gap-3 rounded-md border px-4 py-2",
        checked ? "border-foreground" : "border-border",
      )}
    >
      <input
        type="radio"
        name={name}
        checked={checked}
        onChange={onChange}
        className="size-5"
      />
      <span>{children}</span>
    </label>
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
    <div className="mt-2">
      <label htmlFor={id} className="block text-base">
        {label}
      </label>
      <input
        id={id}
        inputMode="numeric"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={invalid !== null}
        aria-describedby={invalid ? `${id}-error` : undefined}
        className="mt-1 min-h-11 w-full rounded-md border border-border px-3 text-base"
      />
      {invalid && (
        <p id={`${id}-error`} className="mt-1 text-sm">
          {invalid}
        </p>
      )}
    </div>
  );
}

function ScenarioView({
  scenario,
  data,
}: {
  scenario: Scenario;
  data: ScenariosResponse;
}) {
  const rules = data.budget;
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

  useEffect(() => {
    if (result) markScenarioFinished(scenario.id);
  }, [result, scenario.id]);

  const customReason = reasonText.trim();
  const reasonTooLong = [...customReason].length > MAX_REASON_CHARS;
  const hasReason = presetId !== null || customReason.length > 0;

  // Any change to budget, choice or reason clears the previous reflection (F2 step 5).
  const changed =
    <T,>(set: (v: T) => void) =>
    (value: T) => {
      set(value);
      setReflection(null);
      setReflectionError(null);
    };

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
      .then(setReflection, (error: unknown) =>
        setReflectionError(
          error instanceof ApiFailure
            ? error.message
            : t("error.request_failed"),
        ),
      )
      .finally(() => setSending(false));
  };

  const getReflection = () => {
    const consent = getConsent();
    if (consent === "unknown") setConsentOpen(true);
    else request(consent === "accepted");
  };

  const shown = reflection?.consequences;

  return (
    <Page title={scenario.title}>
      <p className="text-sm font-medium text-muted-foreground">
        {scenario.label}
      </p>

      <Section title={t("practice.setup_title")}>
        <ul className="space-y-3">
          {scenario.setup.map((item, index) => (
            <li key={index} className="rounded-lg bg-muted p-3">
              {item.author && (
                <p className="text-sm font-semibold">{item.author}</p>
              )}
              <p className="whitespace-pre-line">{item.text}</p>
            </li>
          ))}
        </ul>
      </Section>

      {scenario.evidence.length > 0 && (
        <Section title={t("practice.evidence_title")}>
          <ul className="space-y-3">
            {scenario.evidence.map((item, index) => (
              <li key={index} className="rounded-lg border border-border p-3">
                <p className="text-sm text-muted-foreground">{item.label}</p>
                <p className="font-semibold">{item.title}</p>
                <p className="mt-1 whitespace-pre-line">{item.text}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section title={t("practice.budget_title")}>
        <div className="grid gap-2">
          {rules.presets_vnd.map((preset) => (
            <Option
              key={preset}
              name="budget"
              checked={budgetPreset === preset}
              onChange={() => changed(setBudgetPreset)(preset)}
            >
              {formatVnd(preset)}
            </Option>
          ))}
          <Option
            name="budget"
            checked={budgetPreset === "custom"}
            onChange={() => changed(setBudgetPreset)("custom")}
          >
            {t("practice.budget_custom")}
          </Option>
        </div>
        {budgetPreset === "custom" && (
          <AmountInput
            id="budget-custom"
            label={t("practice.budget_custom")}
            value={budgetInput}
            onChange={changed(setBudgetInput)}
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
      </Section>

      <Section title={t("practice.choice_title")}>
        <div className="grid gap-2">
          {(["wait", "decline", "allocate"] as const).map((value) => (
            <Option
              key={value}
              name="choice"
              checked={choice === value}
              onChange={() => changed(setChoice)(value)}
            >
              {t(`practice.choice_${value}`)}
            </Option>
          ))}
        </div>
        {choice === "allocate" && budgetValid && (
          <div className="mt-4">
            <h3 className="mb-2 font-semibold">
              {t("practice.allocation_title")}
            </h3>
            <div className="grid gap-2">
              {(["25", "100", "custom"] as const).map((mode) => (
                <Option
                  key={mode}
                  name="allocation"
                  checked={allocationMode === mode}
                  onChange={() => changed(setAllocationMode)(mode)}
                >
                  {mode === "custom"
                    ? t("practice.allocation_custom")
                    : `${t(`practice.allocation_${mode}`)} · ${formatVnd(
                        presetAllocation(budget, Number(mode)),
                      )}`}
                </Option>
              ))}
            </div>
            {allocationMode === "custom" && (
              <AmountInput
                id="allocation-custom"
                label={t("practice.allocation_custom")}
                value={allocationInput}
                onChange={changed(setAllocationInput)}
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
      </Section>

      {result && budget !== null && (
        <>
          <Section title={t("practice.consequences_title")}>
            {allocation === 0 ? (
              <p className="mb-3">{t("practice.no_exposure")}</p>
            ) : (
              <p className="mb-3">
                {t("practice.allocation_pct", {
                  pct: formatPct(shown?.allocation_pct ?? result.allocationPct),
                })}
              </p>
            )}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {(["favourable", "adverse"] as const).map((side) => {
                const local = result[side];
                const server = shown?.[side];
                return (
                  <div
                    key={side}
                    className="rounded-lg border border-border p-4"
                  >
                    <h3 className="font-semibold">
                      {t(`practice.${side}`, {
                        rate: formatRate(scenario.returns[`${side}_bp`]),
                      })}
                    </h3>
                    <dl className="mt-2 space-y-1">
                      <div className="flex justify-between gap-2">
                        <dt>{t("practice.allocated")}</dt>
                        <dd className="font-medium tabular-nums">
                          {formatVnd(
                            server?.allocated_vnd ?? local.allocatedVnd,
                          )}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-2">
                        <dt>{t("practice.total")}</dt>
                        <dd className="font-medium tabular-nums">
                          {formatVnd(server?.total_vnd ?? local.totalVnd)}
                        </dd>
                      </div>
                    </dl>
                  </div>
                );
              })}
            </div>
            <p className="mt-3 text-sm text-muted-foreground">
              {t("practice.simulation_note")}
            </p>
          </Section>

          {showTransfer && <TransferQuestion scenario={scenario} />}

          <Section title={t("practice.reason_title")}>
            <p className="mb-2 text-sm text-muted-foreground">
              {t("practice.reason_hint")}
            </p>
            <div className="grid gap-2">
              {scenario.reasons.map((reason) => (
                <Option
                  key={reason.id}
                  name="reason"
                  checked={presetId === reason.id}
                  onChange={() => {
                    changed(setPresetId)(reason.id);
                    setReasonText("");
                  }}
                >
                  {reason.text}
                </Option>
              ))}
            </div>
            <label htmlFor="reason-custom" className="mt-3 block">
              {t("practice.reason_custom")}
            </label>
            <textarea
              id="reason-custom"
              value={reasonText}
              rows={3}
              onChange={(e) => {
                changed(setReasonText)(e.target.value);
                if (e.target.value.trim()) setPresetId(null);
              }}
              aria-describedby="reason-counter"
              className="mt-1 w-full rounded-md border border-border p-3 text-base"
            />
            <p
              id="reason-counter"
              className="text-right text-sm text-muted-foreground"
            >
              {t("practice.reason_counter", { n: [...customReason].length })}
            </p>
            {reasonTooLong && (
              <p className="text-sm">{t("practice.reason_too_long")}</p>
            )}
            <Button
              className="mt-3 w-full sm:w-auto"
              disabled={!hasReason || reasonTooLong || sending}
              onClick={getReflection}
            >
              {t("practice.get_reflection")}
            </Button>
            {reflectionError && (
              <div className="mt-3">
                <Alert tone="warning">{reflectionError}</Alert>
              </div>
            )}
            {reflection?.reflection && (
              <ReflectionBlock response={reflection} />
            )}
          </Section>

          <div className="mt-6 flex flex-col gap-2 sm:flex-row">
            {data.scenarios
              .filter((other) => other.id !== scenario.id)
              .map((other) => (
                <a
                  key={other.id}
                  href={href({ name: "practice", id: other.id })}
                  className="inline-flex min-h-11 items-center justify-center rounded-md border border-border px-4"
                >
                  {t("practice.other_scenario")}
                </a>
              ))}
          </div>
        </>
      )}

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
      className="mt-4 rounded-lg border border-border p-4"
      aria-live="polite"
    >
      <h3 className="font-semibold">{t("practice.reflection_title")}</h3>
      {label && <p className="mt-1 text-sm text-muted-foreground">{label}</p>}
      {reflection.span && (
        <p className="mt-2">
          <mark className="rounded bg-highlight px-1">{reflection.span}</mark>
        </p>
      )}
      <p className="mt-2">{reflection.text}</p>
      <p className="mt-2 font-medium">{reflection.question}</p>
      <p className="mt-3 text-sm text-muted-foreground">
        {t("practice.change_hint")}
      </p>
    </div>
  );
}

function TransferQuestion({ scenario }: { scenario: Scenario }) {
  const [answered, setAnswered] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const transfer = scenario.transfer;
  return (
    <Section title={t("transfer.title")}>
      <p className="mb-2">{transfer.prompt}</p>
      {!done && (
        <div className="grid gap-2">
          {transfer.options.map((option) => (
            <Option
              key={option.id}
              name="transfer"
              checked={answered === option.id}
              onChange={() => {
                setAnswered(option.id);
                setDone(true);
              }}
            >
              {option.text}
            </Option>
          ))}
          <Button variant="outline" onClick={() => setDone(true)}>
            {t("transfer.skip")}
          </Button>
        </div>
      )}
      {done && (
        <div className="mt-3 rounded-lg bg-muted p-4">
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
    </Section>
  );
}
