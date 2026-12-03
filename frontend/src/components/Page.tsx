import type { MouseEvent, ReactNode } from "react";
import { ArrowLeft, ArrowUp, Quote, Wallet } from "lucide-react";
import { AccountEntry, AccountLink } from "@/components/Account";
import { Disclaimer } from "@/components/Disclaimer";
import { GlossaryButton, GlossaryProvider } from "@/components/Glossary";
import { TourButton } from "@/components/Tour";
import { Logo } from "@/components/Logo";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { href } from "@/lib/router";

/** Where the page sits, for the app-bar links: a flow or a home section. */
export type Flow = "practice" | "check" | "guide" | "help";

type Width = "narrow" | "wide" | "full";

export const CONTAINER: Record<Width, string> = {
  narrow: "mx-auto w-full max-w-2xl px-4 sm:px-6",
  wide: "mx-auto w-full max-w-6xl px-4 sm:px-6",
  full: "w-full",
};

/** Same-address click on a home section link: scroll instead of doing nothing. */
function sectionClick(section: "guide" | "help") {
  return (event: MouseEvent<HTMLAnchorElement>) => {
    if (window.location.hash !== href({ name: "home", section })) return;
    event.preventDefault();
    document.getElementById(section)?.scrollIntoView();
  };
}

function NavLink({
  to,
  on,
  onClick,
  children,
}: {
  to: string;
  on: boolean;
  onClick?: (event: MouseEvent<HTMLAnchorElement>) => void;
  children: ReactNode;
}) {
  return (
    <a
      href={to}
      onClick={onClick}
      aria-current={on ? "page" : undefined}
      className={cn(
        "inline-flex min-h-11 items-center rounded-full px-4 font-medium motion-safe:transition-colors",
        on
          ? "bg-accent-soft text-accent-strong"
          : "text-foreground hover:bg-sunken",
      )}
    >
      {children}
    </a>
  );
}

function AppBar({ back, flow }: { back: boolean; flow?: Flow }) {
  return (
    <header className="sticky top-0 z-30 border-b border-border/70 bg-background">
      <div
        className={cn(CONTAINER.wide, "flex h-16 items-center gap-2 lg:h-20")}
      >
        {back && (
          <a
            href={href({ name: "home" })}
            aria-label={t("common.back_home")}
            className="-ml-2 grid size-11 place-items-center rounded-full hover:bg-sunken lg:hidden"
          >
            <ArrowLeft aria-hidden className="size-5" />
          </a>
        )}
        <a
          href={href({ name: "home" })}
          className="mr-4 inline-flex min-h-11 shrink-0 items-center rounded-full"
        >
          <Logo />
        </a>
        <nav
          aria-label={t("nav.label")}
          className="hidden flex-1 items-center justify-between lg:flex"
        >
          {/* The two flows share one style; neither is primary (F1). */}
          <ul className="flex gap-1">
            <li>
              <NavLink to={href({ name: "path" })} on={flow === "practice"}>
                {t("home.practice")}
              </NavLink>
            </li>
            <li>
              <NavLink to={href({ name: "check" })} on={flow === "check"}>
                {t("home.check")}
              </NavLink>
            </li>
          </ul>
          <ul className="flex gap-1">
            <li>
              <NavLink
                to={href({ name: "home", section: "guide" })}
                on={flow === "guide"}
                onClick={sectionClick("guide")}
              >
                {t("nav.guide")}
              </NavLink>
            </li>
            <li>
              <NavLink
                to={href({ name: "home", section: "help" })}
                on={flow === "help"}
                onClick={sectionClick("help")}
              >
                {t("nav.help")}
              </NavLink>
            </li>
          </ul>
        </nav>
        {/* Optional sign-in (F8): on every screen size, never in front of an action. */}
        <div className="ml-auto lg:ml-2">
          <AccountEntry />
        </div>
      </div>
    </header>
  );
}

function FooterLink({
  to,
  onClick,
  children,
}: {
  to: string;
  onClick?: (event: MouseEvent<HTMLAnchorElement>) => void;
  children: ReactNode;
}) {
  return (
    <li>
      <a
        href={to}
        onClick={onClick}
        className="inline-flex min-h-10 items-center text-foreground/80 transition-colors hover:text-accent"
      >
        {children}
      </a>
    </li>
  );
}

function FooterColumn({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <div>
      <h2 className="font-sans text-xs font-semibold tracking-[0.14em] text-muted-foreground uppercase">
        {title}
      </h2>
      <ul className="mt-4 space-y-1">{children}</ul>
    </div>
  );
}

function FooterFact({
  icon: Icon,
  children,
}: {
  icon: typeof Wallet;
  children: ReactNode;
}) {
  return (
    <li className="inline-flex items-center gap-2 rounded-full border border-border px-3 py-1.5 text-sm text-foreground/80">
      <Icon aria-hidden className="size-4 shrink-0 text-accent" />
      {children}
    </li>
  );
}

/** Site footer on the dark band: brand, product links, learning links, data controls, disclaimer. */
function SiteFooter({ extra }: { extra?: ReactNode }) {
  return (
    <footer
      aria-label={t("footer.label")}
      className="on-band mt-16 bg-band text-foreground"
    >
      <div className={cn(CONTAINER.wide, "pt-14 pb-8 lg:pt-20")}>
        <div className="grid gap-12 sm:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr_1fr] lg:gap-10">
          <div className="max-w-sm">
            <a
              href={href({ name: "home" })}
              className="inline-flex min-h-11 items-center"
            >
              <Logo />
            </a>
            <p className="mt-4 text-foreground/75">{t("footer.tagline")}</p>
            <ul className="mt-6 flex flex-wrap gap-2">
              <FooterFact icon={Wallet}>{t("footer.fact_virtual")}</FooterFact>
              <FooterFact icon={Quote}>{t("footer.fact_sources")}</FooterFact>
            </ul>
          </div>
          <FooterColumn title={t("footer.product")}>
            <FooterLink to={href({ name: "path" })}>
              {t("home.practice")}
            </FooterLink>
            <FooterLink to={href({ name: "check" })}>
              {t("home.check")}
            </FooterLink>
          </FooterColumn>
          <FooterColumn title={t("footer.learn")}>
            <FooterLink
              to={href({ name: "home", section: "guide" })}
              onClick={sectionClick("guide")}
            >
              {t("nav.guide")}
            </FooterLink>
            <FooterLink
              to={href({ name: "home", section: "help" })}
              onClick={sectionClick("help")}
            >
              {t("nav.help")}
            </FooterLink>
          </FooterColumn>
          <FooterColumn title={t("footer.data")}>
            <FooterLink
              to={href({ name: "home", section: "help" })}
              onClick={sectionClick("help")}
            >
              {t("footer.privacy")}
            </FooterLink>
            <li>
              <AccountLink className="inline-flex min-h-10 cursor-pointer items-center text-foreground/80 transition-colors hover:text-accent" />
            </li>
            {extra && <li>{extra}</li>}
          </FooterColumn>
        </div>

        <div className="mt-14 rounded-2xl border border-border bg-foreground/5 px-4 py-3 sm:px-5">
          <Disclaimer />
        </div>
        <div className="mt-8 flex flex-col gap-4 border-t border-border pt-6 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
          <p>
            © {t("home.title")} · {t("footer.demo")}
          </p>
          <button
            type="button"
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
            className="inline-flex min-h-10 cursor-pointer items-center gap-1.5 self-start text-foreground/80 transition-colors hover:text-accent sm:self-auto"
          >
            {t("footer.top")}
            <ArrowUp aria-hidden className="size-4" />
          </button>
        </div>
      </div>
    </footer>
  );
}

/** Shared layout: app bar, content, disclaimer footer. From 360 px. */
export function Page({
  title,
  eyebrow,
  lead,
  back = true,
  width = "narrow",
  flow,
  glossary = false,
  tour = false,
  children,
  footer,
}: {
  title?: string;
  eyebrow?: ReactNode;
  lead?: ReactNode;
  back?: boolean;
  width?: Width;
  /** Which flow the page belongs to, for the desktop app-bar links. */
  flow?: Flow;
  /** Show the `help.glossary` button at the top of the screen (F1). */
  glossary?: boolean;
  /** Show “Xem hướng dẫn” next to it (F1 Walkthrough). */
  tour?: boolean;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <GlossaryProvider>
      <div className="flex min-h-dvh flex-col">
        <AppBar back={back} flow={flow} />
        <main
          className={cn(
            CONTAINER[width],
            // Room for the phone sticky action bar, when the page has one.
            width === "full"
              ? "flex-1"
              : "flex-1 py-6 has-[.sticky-bar]:pb-28 lg:py-10 lg:has-[.sticky-bar]:pb-10",
          )}
        >
          {(title || eyebrow) && (
            <div data-tour="page-title" className="mb-6">
              {eyebrow && <div className="mb-2">{eyebrow}</div>}
              {title && (
                <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
                  {title}
                </h1>
              )}
              {lead && <div className="mt-2 text-muted-foreground">{lead}</div>}
              {(glossary || tour) && (
                <div className="mt-4 flex flex-wrap items-center gap-2">
                  {glossary && <GlossaryButton />}
                  {tour && <TourButton />}
                </div>
              )}
            </div>
          )}
          {!title && !eyebrow && glossary && (
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <GlossaryButton />
            </div>
          )}
          {children}
        </main>
        <SiteFooter extra={footer} />
      </div>
    </GlossaryProvider>
  );
}

export function Section({
  title,
  id,
  icon,
  description,
  children,
  className,
  tour,
}: {
  title: string;
  id?: string;
  /** `data-tour` marker for the guided tour (F1). */
  tour?: string;
  icon?: ReactNode;
  description?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      id={id}
      data-tour={tour}
      className={cn("mt-8 first:mt-0", className)}
    >
      <h2 className="flex items-center gap-2 text-lg font-semibold [&_svg]:size-5 [&_svg]:text-muted-foreground">
        {icon}
        {title}
      </h2>
      {description && (
        <p className="mt-1 text-muted-foreground">{description}</p>
      )}
      <div className="mt-3">{children}</div>
    </section>
  );
}

/** One obvious next action: fixed to the bottom on phones, inline from `lg`. */
export function StickyActions({ children }: { children: ReactNode }) {
  return (
    <>
      <div className="sticky-bar fixed inset-x-0 bottom-0 z-20 border-t border-border bg-surface/95 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] shadow-bar backdrop-blur lg:static lg:mt-8 lg:border-0 lg:bg-transparent lg:p-0 lg:shadow-none lg:backdrop-blur-none">
        <div className="mx-auto flex max-w-2xl gap-2 *:flex-1 lg:max-w-none lg:*:flex-none">
          {children}
        </div>
      </div>
    </>
  );
}
