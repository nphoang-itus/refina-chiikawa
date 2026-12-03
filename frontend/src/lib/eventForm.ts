import type { components } from "@/api/schema";

type EventDetail = components["schemas"]["EventDetail"];
export type OrderLevel = components["schemas"]["OrderLevel"];

/** A fictional lesson opens with the form it teaches, whatever the user's
 *  level; a real event opens at the user's level (F10 “Forms”). */
export function openingLevel(
  event: Pick<EventDetail, "fictional" | "form">,
  userLevel: OrderLevel,
): OrderLevel {
  const form = event.fictional ? event.form : null;
  return form && form !== "watch" ? form : userLevel;
}

/** A watch-only lesson offers waiting or declining, never a buy (F10). */
export function eventChoices(
  event: Pick<EventDetail, "fictional" | "form">,
): readonly ("wait" | "decline" | "buy")[] {
  return isWatch(event) ? ["wait", "decline"] : ["wait", "decline", "buy"];
}

export function isWatch(event: Pick<EventDetail, "fictional" | "form">) {
  return event.fictional && event.form === "watch";
}
