import type { ReactNode } from "react";
import { ArrowLeft } from "lucide-react";
import { Disclaimer } from "@/components/Disclaimer";
import { Logo } from "@/components/Logo";
import { t } from "@/copy/t";
import { cn } from "@/lib/cn";
import { href } from "@/lib/router";

export type Flow = "practice" | "check";

type Width = "narrow" | "wide";

export const CONTAINER: Record<Width, string> = {
  narrow: "mx-auto w-full max-w-2xl px-4 sm:px-6",
  wide: "mx-auto w-full max-w-6xl px-4 sm:px-6",
};

function AppBar({ back, flow }: { back: boolean; flow?: Flow }) {
  const links = [
    { to: href({ name: "home" }), label: t("nav.home"), on: !flow },
    {
      to: href({ name: "practice", id: null }),
      label: t("home.practice"),
      on: flow === "practice",
    },
    {
      to: href({ name: "check" }),
      label: t("home.check"),
      on: flow === "check",
    },
  ];
  return (
    <header className="sticky top-0 z-30 bg-background/70 backdrop-blur-md lg:bg-transparent lg:backdrop-blur-none">
      <div
        className={cn(
          CONTAINER.wide,
          "flex h-16 items-center gap-4 lg:grid lg:h-20 lg:grid-cols-[1fr_auto_1fr]",
        )}
      >
        <div className="flex shrink-0 items-center gap-1">
          {back && (
            <a
              href={href({ name: "home" })}
              aria-label={t("common.back_home")}
              className="-ml-2 grid size-11 place-items-center rounded-full hover:bg-surface lg:hidden"
            >
              <ArrowLeft aria-hidden className="size-5" />
            </a>
          )}
          <a
            href={href({ name: "home" })}
            className="inline-flex min-h-11 items-center rounded-full"
          >
            <Logo />
          </a>
        </div>
        {/* Desktop pill navigation; the two flows share one style. */}
        <nav aria-label={t("nav.label")} className="hidden lg:block">
          <ul className="flex gap-1 rounded-full bg-surface/80 p-1 shadow-card backdrop-blur">
            {links.map((link) => (
              <li key={link.to}>
                <a
                  aria-current={link.on ? "page" : undefined}
                  className={cn(
                    "inline-flex min-h-11 items-center rounded-full px-5 font-medium motion-safe:transition-colors",
                    link.on
                      ? "bg-accent text-accent-foreground"
                      : "text-muted-foreground hover:text-foreground",
                  )}
                  href={link.to}
                >
                  {link.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <div className="hidden lg:block" />
      </div>
    </header>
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
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <div className="flex min-h-dvh flex-col">
      <AppBar back={back} flow={flow} />
      <main
        className={cn(
          CONTAINER[width],
          // Room for the phone sticky action bar, when the page has one.
          "flex-1 py-6 has-[.sticky-bar]:pb-28 lg:py-10 lg:has-[.sticky-bar]:pb-10",
        )}
      >
        {(title || eyebrow) && (
          <div className="mb-6">
            {eyebrow && <div className="mb-2">{eyebrow}</div>}
            {title && (
              <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
                {title}
              </h1>
            )}
            {lead && <div className="mt-2 text-muted-foreground">{lead}</div>}
          </div>
        )}
        {children}
      </main>
      <footer>
        <div className={cn(CONTAINER[width], "pb-6")}>
          <div className="rounded-card bg-surface/60 px-5 py-4 backdrop-blur">
            <Disclaimer />
            {footer && <div className="mt-2">{footer}</div>}
          </div>
        </div>
      </footer>
    </div>
  );
}

export function Section({
  title,
  id,
  icon,
  description,
  children,
  className,
}: {
  title: string;
  id?: string;
  icon?: ReactNode;
  description?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section id={id} className={cn("mt-8 first:mt-0", className)}>
      <h2 className="flex items-center gap-2 text-lg font-semibold [&_svg]:size-5 [&_svg]:text-muted-foreground">
        {icon}
        {title}
      </h2>
      {description && (
        <p className="mt-1 text-sm text-muted-foreground">{description}</p>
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
