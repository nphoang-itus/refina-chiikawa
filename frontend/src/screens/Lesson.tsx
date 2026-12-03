import { useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CircleCheck,
  CircleX,
  Search,
  Sparkles,
} from "lucide-react";
import {
  ApiFailure,
  api,
  type AnswerResult,
  type PathResponse,
  type QuizResponse,
  type SavedLesson,
} from "@/api/client";
import { GlossaryText } from "@/components/Glossary";
import { TourCoach } from "@/components/Tour";
import { useTourScreen } from "@/state/tour";
import { MasteryList } from "@/components/Mastery";
import { Page, Section, StickyActions } from "@/components/Page";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChoiceCard } from "@/components/ui/choice";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatVietnamTime } from "@/lib/format";
import { href } from "@/lib/router";
import { useLoad, withSession } from "@/lib/useLoad";

type Question = SavedLesson["questions"][number];

/** F9 lesson and quiz, shown as saved: a saved lesson is never regenerated. */
export function Lesson({ id }: { id: string }) {
  const [lesson, reload] = useLoad(
    () => withSession(() => api.lesson(id)),
    `lesson:${id}`,
  );
  const [path] = useLoad(() => withSession(api.path), "path");

  if (lesson.state === "loading") {
    return (
      <Page width="wide" flow="practice">
        <p>{t("common.loading")}</p>
      </Page>
    );
  }
  if (lesson.state === "error") {
    return (
      <Page width="wide" flow="practice" title={t("lesson.eyebrow")}>
        <Alert tone="warning">
          {lesson.status === 404 ? t("lesson.not_found") : lesson.message}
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
  }
  return (
    <LessonView
      lesson={lesson.data}
      path={path.state === "ready" ? path.data : null}
      onConflict={reload}
    />
  );
}

/** Label for how the lesson was written (F9 table, SPEC §7). */
function modeLabel(lesson: SavedLesson): string {
  if (lesson.lesson_mode === "ai") return t("lesson.ai_label");
  return lesson.fallback_reason === "ai_unavailable"
    ? t("lesson.authored_ai_down")
    : t("lesson.authored");
}

function LessonView({
  lesson,
  path,
  onConflict,
}: {
  lesson: SavedLesson;
  path: PathResponse | null;
  onConflict: () => void;
}) {
  const topicTitle = (id: string) =>
    path?.topics.find((topic) => topic.id === id)?.title ?? "";
  const source =
    path?.lessons.find((l) => l.id === lesson.scenario_id)?.title ??
    path?.events.find((e) => e.id === lesson.scenario_id)?.title;
  const [mastery, setMastery] = useState<QuizResponse["mastery"] | null>(null);
  useTourScreen("lesson");

  return (
    <Page
      width="wide"
      flow="practice"
      glossary
      tour
      eyebrow={
        <span data-tour="lesson-label" className="inline-block">
          <Badge
            tone={lesson.lesson_mode === "ai" ? "accent" : "neutral"}
            icon={lesson.lesson_mode === "ai" ? <Sparkles /> : <BookOpen />}
          >
            {modeLabel(lesson)}
          </Badge>
        </span>
      }
      title={topicTitle(lesson.topic_id) || t("lesson.eyebrow")}
      lead={
        <>
          {source && <span>{t("lesson.from", { title: source })} · </span>}
          {t("lesson.created_at", {
            time: formatVietnamTime(lesson.created_at),
          })}
        </>
      }
    >
      <TourCoach part="lesson" />
      <div className="lg:grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] lg:gap-10">
        <div>
          <article data-tour="lesson-body" className="space-y-8">
            {lesson.sections.map((section, index) => (
              <section key={index}>
                <h2 className="font-display text-xl font-bold tracking-tight sm:text-2xl">
                  <GlossaryText text={section.heading} />
                </h2>
                <p className="mt-2 text-lg leading-relaxed">
                  <GlossaryText text={section.body} />
                </p>
              </section>
            ))}
            {lesson.personal && (
              <section className="rounded-card bg-tint-butter/70 p-5 sm:p-6">
                <h2 className="font-semibold">{t("lesson.personal_title")}</h2>
                {lesson.personal.span && (
                  <p className="mt-3">
                    <mark className="rounded bg-surface px-1.5 py-0.5 text-foreground">
                      {t("common.quote", { text: lesson.personal.span })}
                    </mark>
                  </p>
                )}
                <p className="mt-3">
                  <GlossaryText text={lesson.personal.text} />
                </p>
              </section>
            )}
            {lesson.habit && (
              <section className="rounded-card bg-tint-sky/70 p-5 sm:p-6">
                <h2 className="font-semibold">{t("habit.lesson_title")}</h2>
                <p className="mt-3">
                  <GlossaryText text={lesson.habit.text} />
                </p>
                <p className="mt-3 text-muted-foreground">
                  <GlossaryText text={t("habit.note")} />
                </p>
              </section>
            )}
          </article>

          <Quiz lesson={lesson} onGraded={setMastery} onConflict={onConflict} />
        </div>

        <aside className="mt-10 space-y-5 lg:sticky lg:top-24 lg:mt-0 lg:self-start">
          <Card>
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <Search aria-hidden className="size-5" />
              {t("lesson.check_real")}
            </h2>
            <p className="mt-2 text-muted-foreground">
              <GlossaryText text={t("lesson.check_real_hint")} />
            </p>
            <ButtonLink
              variant="outline"
              className="mt-4"
              href={href({ name: "check" })}
            >
              {t("lesson.check_real")}
              <ArrowRight aria-hidden />
            </ButtonLink>
          </Card>
          {mastery && path && (
            <Card aria-live="polite" data-tour="lesson-mastery">
              <h2 className="text-lg font-semibold">
                {t("quiz.mastery_title")}
              </h2>
              <div className="mt-4">
                <MasteryList
                  topics={Object.entries(mastery).map(([id, level]) => ({
                    id,
                    title: topicTitle(id) || id,
                    mastery: level,
                  }))}
                />
              </div>
            </Card>
          )}
          <ButtonLink
            variant="ghost"
            className="w-full"
            href={href({ name: "path" })}
          >
            {t("practice.back_path")}
          </ButtonLink>
        </aside>
      </div>
    </Page>
  );
}

/** Three authored questions graded by the server; no total score (F9). */
function Quiz({
  lesson,
  onGraded,
  onConflict,
}: {
  lesson: SavedLesson;
  onGraded: (mastery: QuizResponse["mastery"]) => void;
  onConflict: () => void;
}) {
  const [picked, setPicked] = useState<Record<string, string>>({});
  const [results, setResults] = useState<Record<string, AnswerResult>>(() =>
    Object.fromEntries(lesson.answers.map((a) => [a.question_id, a])),
  );
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const open = lesson.questions.filter((q) => !results[q.id]);
  const answers = open
    .filter((q) => picked[q.id])
    .map((q) => ({ question_id: q.id, option_id: picked[q.id] }));

  const submit = () => {
    if (answers.length === 0) return setError(t("quiz.pick_one"));
    setSending(true);
    setError(null);
    api
      .answerQuiz({ lesson_id: lesson.lesson_id, answers })
      .then(
        (response) => {
          setResults((r) => ({
            ...r,
            ...Object.fromEntries(
              response.results.map((a) => [a.question_id, a]),
            ),
          }));
          onGraded(response.mastery);
        },
        (e: unknown) => {
          if (e instanceof ApiFailure && e.code === "already_answered")
            return onConflict();
          setError(
            e instanceof ApiFailure ? e.message : t("error.request_failed"),
          );
        },
      )
      .finally(() => setSending(false));
  };

  return (
    <Section
      title={t("quiz.title")}
      description={<GlossaryText text={t("quiz.lead")} />}
      tour="lesson-quiz"
      className="mt-12 border-t border-border pt-10"
    >
      <ol className="space-y-5">
        {lesson.questions.map((question, index) => (
          <li key={question.id}>
            <QuestionCard
              n={index + 1}
              question={question}
              picked={picked[question.id]}
              onPick={(option) =>
                setPicked((p) => ({ ...p, [question.id]: option }))
              }
              result={results[question.id]}
            />
          </li>
        ))}
      </ol>
      {error && (
        <div className="mt-4">
          <Alert tone="warning">{error}</Alert>
        </div>
      )}
      {open.length > 0 && (
        <StickyActions>
          <Button size="lg" disabled={sending} onClick={submit}>
            {t("quiz.submit")}
          </Button>
        </StickyActions>
      )}
    </Section>
  );
}

function QuestionCard({
  n,
  question,
  picked,
  onPick,
  result,
}: {
  n: number;
  question: Question;
  picked: string | undefined;
  onPick: (option: string) => void;
  result: AnswerResult | undefined;
}) {
  const optionText = (id: string) =>
    question.options.find((o) => o.id === id)?.text ?? "";
  return (
    <Card>
      <fieldset>
        <legend className="text-sm font-medium text-muted-foreground">
          {t("quiz.question_n", { n })}
        </legend>
        <p className="mt-1 text-lg font-semibold">
          <GlossaryText text={question.text} />
        </p>
        {result ? (
          <div className="mt-4 space-y-3" aria-live="polite">
            <p
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold",
                result.correct
                  ? "bg-accent-soft text-accent-strong"
                  : "bg-warning-soft text-warning-ink",
              )}
            >
              {result.correct ? (
                <CircleCheck aria-hidden className="size-5" />
              ) : (
                <CircleX aria-hidden className="size-5" />
              )}
              {t(result.correct ? "quiz.correct" : "quiz.incorrect")}
            </p>
            <div className="rounded-control bg-sunken p-4">
              <p className="text-sm text-muted-foreground">
                {t("quiz.your_answer")}
              </p>
              <p className="font-medium">
                <GlossaryText text={optionText(result.option_id)} />
              </p>
              <p className="mt-2">
                <GlossaryText text={result.explanation} />
              </p>
            </div>
            {!result.correct && (
              <div className="rounded-control border border-border p-4">
                <p className="text-sm text-muted-foreground">
                  {t("quiz.correct_answer")}
                </p>
                <p className="font-medium">
                  <GlossaryText text={optionText(result.correct_option_id)} />
                </p>
                <p className="mt-2">
                  <GlossaryText text={result.correct_explanation} />
                </p>
              </div>
            )}
          </div>
        ) : (
          <div className="mt-4 grid gap-2">
            {question.options.map((option) => (
              <ChoiceCard
                key={option.id}
                name={`q-${question.id}`}
                checked={picked === option.id}
                onChange={() => onPick(option.id)}
              >
                {option.text}
              </ChoiceCard>
            ))}
          </div>
        )}
      </fieldset>
    </Card>
  );
}
