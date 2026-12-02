import type { ReactNode } from "react";
import { Disclaimer } from "@/components/Disclaimer";
import { t } from "@/copy/t";
import { href } from "@/lib/router";

/** Shared layout: from 360 px, one column, disclaimer at the bottom. */
export function Page({
  title,
  back = true,
  children,
}: {
  title: string;
  back?: boolean;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-6">
      {back && (
        <a
          href={href({ name: "home" })}
          className="mb-4 inline-flex min-h-11 items-center text-base underline underline-offset-4"
        >
          {t("common.back_home")}
        </a>
      )}
      <h1 className="mb-4 text-2xl font-semibold">{title}</h1>
      {children}
      <Disclaimer />
    </main>
  );
}

export function Section({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="mt-6">
      <h2 className="mb-2 text-lg font-semibold">{title}</h2>
      {children}
    </section>
  );
}
