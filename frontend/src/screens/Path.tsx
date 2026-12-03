import {
  ArrowRight,
  BookOpen,
  Building2,
  Check,
  Compass,
  Landmark,
  Repeat,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import {
  api,
  type EventSummary,
  type PathResponse,
  type LessonSummary,
} from "@/api/client";
import { SignInCard } from "@/components/Account";
import { GenerateButton } from "@/components/Generate";
import { GlossaryText } from "@/components/Glossary";
import { TourCoach, TourOffer } from "@/components/Tour";
import { useTourScreen } from "@/state/tour";
import { useConsent } from "@/state/session";
import { MasteryList } from "@/components/Mastery";
import { Page, Section } from "@/components/Page";
import { Peep } from "@/components/Peep";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { hasKey, t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { formatDate, formatVietnamTime } from "@/lib/format";
import { href } from "@/lib/router";
import { useLoad, withSession } from "@/lib/useLoad";

type PathLesson = PathResponse["lessons"][number];

/** F9 learning path: lessons in order, real events, mastery and saved lessons.
 *  Nothing is locked; code marks one suggested item. */
export function Path({ signinFailed = false }: { signinFailed?: boolean }) {
  // AI consent only changes suggestion rule 3 (F9), so it is part of the key.
  const consent = useConsent();
  const [path] = useLoad(
    () => withSession(() => api.path(consent === "accepted")),
    `path:${consent}`,
  );
  const [saved] = useLoad(() => withSession(api.lessons), "lessons");
  useTourScreen("path");

  return (
    <Page
      width="wide"
      flow="practice"
      glossary
      tour
      title={t("path.title")}
      lead={<GlossaryText text={t("path.lead")} />}
    >
      {signinFailed && (
        <Alert tone="warning" className="mb-6">
          {t("account.signin_failed")}
        </Alert>
      )}
      {path.state === "loading" && <p>{t("common.loading")}</p>}
      {path.state === "error" && <Alert tone="warning">{path.message}</Alert>}
      {path.state === "ready" && (
        <PathView
          path={path.data}
          saved={saved.state === "ready" ? saved.data.lessons : null}
        />
      )}
    </Page>
  );
}

function topicTitle(path: PathResponse, id: string): string {
  return path.topics.find((topic) => topic.id === id)?.title ?? id;
}

/** A beginner lesson is a scenario or a fictional event (F9). */
function lessonHref(lesson: PathLesson): string {
  const name = lesson.kind === "event" ? "event" : "practice";
  return href({ name, id: lesson.id });
}

/** Where the suggestion points: a lesson, an event, or a lesson of the topic to review. */
function suggestionTarget(path: PathResponse): {
  title: string;
  detail: string;
  to: string | null;
  generateTopic?: string;
} | null {
  const s = path.suggestion;
  if (!s) return null;
  if (s.kind === "generated")
    return {
      title: t("path.suggested_generate", { topic: topicTitle(path, s.id) }),
      detail: t("path.generate_note"),
      to: null,
      generateTopic: s.id,
    };
  if (s.kind === "lesson") {
    const lesson = path.lessons.find((l) => l.id === s.id);
    if (!lesson) return null;
    return {
      title: lesson.title,
      detail: t("path.lesson_n", { n: lesson.order }),
      to: lessonHref(lesson),
    };
  }
  if (s.kind === "event") {
    const event = path.events.find((e) => e.id === s.id);
    if (!event) return null;
    return {
      title: event.title,
      detail: `${event.company.ticker} · ${t("path.events_title")}`,
      to: href({ name: "event", id: event.id }),
    };
  }
  const lesson = path.lessons.find((l) => l.topic_id === s.id);
  return {
    title: t("path.suggested_review", { topic: topicTitle(path, s.id) }),
    detail: lesson ? lesson.title : "",
    to: lesson ? lessonHref(lesson) : null,
  };
}

/** Group beginner lessons by stage while keeping `order` ascending across scenarios and fictional events. */
export function groupLessonsByStage(
  lessons: PathLesson[],
): { stage: number; lessons: PathLesson[] }[] {
  const ordered = [...lessons].sort((a, b) => a.order - b.order);
  const byStage = new Map<number, PathLesson[]>();
  for (const lesson of ordered) {
    const group = byStage.get(lesson.stage);
    if (group) group.push(lesson);
    else byStage.set(lesson.stage, [lesson]);
  }
  return [...byStage.entries()]
    .sort(([a], [b]) => a - b)
    .map(([stage, items]) => ({ stage, lessons: items }));
}

export function PathView({
  path,
  saved,
}: {
  path: PathResponse;
  saved: LessonSummary[] | null;
}) {
  const suggestion = suggestionTarget(path);
  const suggestedId = path.suggestion?.id;
  const stages = groupLessonsByStage(path.lessons);
  // The tour is offered while nothing is finished; it guides the first basic
  // real event of the list (F1 Walkthrough).
  const fresh =
    !path.lessons.some((l) => l.state === "done") &&
    !path.events.some((e) => e.state === "done");
  const guided =
    path.events.find((e) => e.level === "basic") ?? path.events[0] ?? null;
  return (
    <div className="lg:grid lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] lg:gap-10">
      <TourCoach
        part="path"
        startEvent={guided && { id: guided.id, title: guided.title }}
      />
      <div>
        {fresh && <TourOffer />}
        {suggestion ? (
          <div data-tour="path-suggestion">
            <SuggestionCard {...suggestion} path={path} />
          </div>
        ) : (
          <Alert>{t("path.all_done")}</Alert>
        )}

        <Section
          title={t("path.lessons_title")}
          icon={<BookOpen />}
          tour="path-lessons"
          className="mt-10"
        >
          <div className="space-y-8">
            {stages.map(({ stage, lessons }) => {
              const titleKey = `path.stage_${stage}_title`;
              const goalKey = `path.stage_${stage}_goal`;
              return (
                <div key={stage}>
                  {hasKey(titleKey) && (
                    <div className="mb-3">
                      <h3 className="text-base font-semibold text-foreground">
                        {t(titleKey)}
                      </h3>
                      {hasKey(goalKey) && (
                        <p className="mt-1 text-muted-foreground">
                          <GlossaryText text={t(goalKey)} />
                        </p>
                      )}
                    </div>
                  )}
                  <ol start={lessons[0]?.order} className="space-y-3">
                    {lessons.map((lesson) => (
                      <LessonRow
                        key={lesson.id}
                        lesson={lesson}
                        topic={topicTitle(path, lesson.topic_id)}
                        suggested={
                          path.suggestion?.kind === "lesson" &&
                          lesson.id === suggestedId
                        }
                      />
                    ))}
                  </ol>
                </div>
              );
            })}
          </div>
        </Section>

        <Section
          title={t("path.events_title")}
          icon={<Landmark />}
          tour="path-events"
          description={<GlossaryText text={t("path.events_note")} />}
          className="mt-10"
        >
          <ul className="grid gap-3 sm:grid-cols-2">
            {path.events.map((event) => (
              <EventCard
                key={event.id}
                event={event}
                suggested={
                  path.suggestion?.kind === "event" && event.id === suggestedId
                }
              />
            ))}
          </ul>
        </Section>

        <Section
          title={t("path.generated_title")}
          icon={<Sparkles />}
          tour="path-generated"
          description={<GlossaryText text={t("path.generate_note")} />}
          className="mt-10"
        >
          {path.generated.length > 0 && (
            <ol className="mb-4 space-y-3">
              {path.generated.map((lesson) => (
                <LessonRow
                  key={lesson.id}
                  lesson={lesson}
                  topic={topicTitle(path, lesson.topic_id)}
                  suggested={false}
                  numbered={false}
                />
              ))}
            </ol>
          )}
          {/* Shown once every beginner lesson is done; never required (F11). */}
          {path.lessons.every((l) => l.state === "done") ? (
            <GenerateButton path={path} topicId={null} />
          ) : (
            <p className="text-muted-foreground">
              <GlossaryText text={t("path.generated_empty")} />
            </p>
          )}
        </Section>
      </div>

      <aside className="mt-10 space-y-5 lg:sticky lg:top-24 lg:mt-0 lg:self-start">
        <SignInCard />
        <Card data-tour="path-order-level">
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <SlidersHorizontal aria-hidden className="size-5" />
            {t("path.order_level_title")}
          </h2>
          <p className="mt-2">
            <GlossaryText text={t(`path.order_level_${path.order_level}`)} />
          </p>
          <p className="mt-2 text-muted-foreground">
            <GlossaryText text={t("path.order_level_note")} />
          </p>
        </Card>
        {path.habits.length > 0 && (
          <Card>
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <Repeat aria-hidden className="size-5" />
              {t("habit.title")}
            </h2>
            <ul className="mt-3 space-y-2">
              {path.habits.map((habit) => (
                <li key={habit.id}>
                  <GlossaryText
                    text={t(`habit.${habit.id}`, {
                      count: habit.count,
                      window: habit.window ?? "",
                      last: habit.last ?? "",
                    })}
                  />
                </li>
              ))}
            </ul>
            <p className="mt-3 text-muted-foreground">
              <GlossaryText text={t("habit.note")} />
            </p>
          </Card>
        )}
        <Card data-tour="path-mastery">
          <h2 className="text-lg font-semibold">{t("path.topics_title")}</h2>
          <div className="mt-4">
            <MasteryList topics={path.topics} />
          </div>
        </Card>
        <Card data-tour="path-saved">
          <h2 className="text-lg font-semibold">{t("path.saved_title")}</h2>
          {saved && saved.length > 0 ? (
            <ul className="mt-3 divide-y divide-border">
              {saved.map((lesson) => (
                <li key={lesson.id}>
                  <a
                    href={href({ name: "lesson", id: lesson.id })}
                    className="flex min-h-11 flex-col justify-center py-2.5 hover:text-accent"
                  >
                    <span className="font-medium">{lesson.title}</span>
                    <span className="text-sm text-muted-foreground">
                      {t("lesson.created_at", {
                        time: formatVietnamTime(lesson.created_at),
                      })}
                    </span>
                  </a>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-muted-foreground">
              {t("path.saved_empty")}
            </p>
          )}
        </Card>
      </aside>
    </div>
  );
}

function SuggestionCard({
  title,
  detail,
  to,
  generateTopic,
  path,
}: {
  title: string;
  detail: string;
  to: string | null;
  generateTopic?: string;
  path: PathResponse;
}) {
  return (
    <div className="relative overflow-hidden rounded-[2rem] bg-pop-sky p-6 sm:p-8">
      <Peep
        name="peep-64"
        className="pointer-events-none absolute -right-4 -bottom-6 hidden h-48 sm:block"
      />
      <p className="flex items-center gap-2 text-sm font-semibold">
        <Compass aria-hidden className="size-4" />
        {t("path.suggested")}
      </p>
      <h2 className="mt-3 max-w-md font-display text-2xl font-bold tracking-tight sm:text-3xl">
        {title}
      </h2>
      {detail && <p className="mt-1 max-w-md text-foreground/80">{detail}</p>}
      {to && (
        <ButtonLink href={to} size="lg" className="mt-5">
          {t("path.start")}
          <ArrowRight aria-hidden />
        </ButtonLink>
      )}
      {generateTopic && (
        <div className="mt-5 max-w-md">
          <GenerateButton path={path} topicId={generateTopic} size="lg" />
        </div>
      )}
    </div>
  );
}

function LessonRow({
  lesson,
  topic,
  suggested,
  numbered = true,
}: {
  lesson: PathLesson;
  topic: string;
  suggested: boolean;
  numbered?: boolean;
}) {
  const done = lesson.state === "done";
  return (
    <li>
      <a
        href={lessonHref(lesson)}
        className={cn(
          "group flex items-center gap-4 rounded-card border bg-surface p-4 hover:shadow-card motion-safe:transition-shadow",
          suggested ? "border-accent ring-1 ring-accent" : "border-border",
        )}
      >
        <span
          aria-hidden
          className={cn(
            "grid size-11 shrink-0 place-items-center rounded-full font-display text-lg font-bold",
            done ? "bg-accent text-accent-foreground" : "bg-sunken",
          )}
        >
          {done ? (
            <Check className="size-5" />
          ) : numbered ? (
            lesson.order
          ) : (
            <Sparkles className="size-5" />
          )}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block text-sm text-muted-foreground">
            {numbered
              ? `${t("path.lesson_n", { n: lesson.order })} · ${topic}`
              : topic}
          </span>
          <span className="mt-0.5 block font-semibold">{lesson.title}</span>
        </span>
        <span className="hidden shrink-0 flex-col items-end gap-1 sm:flex">
          {suggested && <Badge tone="accent">{t("path.suggested")}</Badge>}
          <span className="text-sm text-muted-foreground">
            {t(`path.state_${lesson.state}`)}
          </span>
        </span>
        <ArrowRight
          aria-hidden
          className="size-5 shrink-0 text-muted-foreground group-hover:text-accent"
        />
      </a>
    </li>
  );
}

function EventCard({
  event,
  suggested,
}: {
  event: EventSummary;
  suggested: boolean;
}) {
  return (
    <li>
      <a
        href={href({ name: "event", id: event.id })}
        className={cn(
          "group flex h-full flex-col rounded-card border bg-surface p-4 hover:shadow-card motion-safe:transition-shadow",
          suggested ? "border-accent ring-1 ring-accent" : "border-border",
        )}
      >
        <div className="flex flex-wrap items-center gap-2">
          <Badge icon={<Building2 />}>
            {event.company.ticker} · {event.company.exchange}
          </Badge>
          <Badge>{t(`path.level_${event.level}`)}</Badge>
          {suggested && <Badge tone="accent">{t("path.suggested")}</Badge>}
        </div>
        <span className="mt-3 block flex-1 font-semibold">{event.title}</span>
        <span className="mt-2 block text-sm text-muted-foreground">
          {t("path.decision_date", { date: formatDate(event.decision_date) })}
          {" · "}
          {t(`path.state_${event.state}`)}
        </span>
        <span className="mt-3 inline-flex items-center gap-1.5 font-medium text-accent">
          {t("path.open_event")}
          <ArrowRight aria-hidden className="size-4" />
        </span>
      </a>
    </li>
  );
}
