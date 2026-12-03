import { useEffect, useState } from "react";

/** Home sections that have their own address (`#/guide`, `#/help`). */
export type HomeSection = "guide" | "help";

export type Route =
  | { name: "home"; section?: HomeSection }
  | { name: "path"; signinFailed?: boolean }
  | { name: "practice"; id: string }
  | { name: "lesson"; id: string }
  | { name: "event"; id: string }
  | { name: "check" }
  | { name: "report"; id: string };

export function parseHash(hash: string): Route {
  // The sign-in callback returns to `#/path?signin=failed` on failure (F8).
  const [path, query = ""] = hash.replace(/^#/, "").split("?");
  if (path === "/guide" || path === "/help")
    return { name: "home", section: path.slice(1) as HomeSection };
  // `#/practice` without an id was the old scenario list; the path replaces it.
  if (path === "/path" || path === "/practice")
    return new URLSearchParams(query).get("signin") === "failed"
      ? { name: "path", signinFailed: true }
      : { name: "path" };
  const practice = /^\/practice\/([A-Za-z0-9_-]+)$/.exec(path);
  if (practice) return { name: "practice", id: practice[1] };
  const lesson = /^\/lessons\/([A-Za-z0-9_-]+)$/.exec(path);
  if (lesson) return { name: "lesson", id: lesson[1] };
  const event = /^\/event\/([A-Za-z0-9_-]+)$/.exec(path);
  if (event) return { name: "event", id: event[1] };
  if (path === "/check") return { name: "check" };
  const report = /^\/report\/([A-Za-z0-9_-]+)$/.exec(path);
  if (report) return { name: "report", id: report[1] };
  return { name: "home" };
}

export function href(route: Route): string {
  switch (route.name) {
    case "home":
      return route.section ? `#/${route.section}` : "#/";
    case "path":
      return "#/path";
    case "practice":
      return `#/practice/${route.id}`;
    case "lesson":
      return `#/lessons/${route.id}`;
    case "event":
      return `#/event/${route.id}`;
    case "check":
      return "#/check";
    case "report":
      return `#/report/${route.id}`;
  }
}

export function navigate(route: Route): void {
  window.location.hash = href(route);
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parseHash(window.location.hash));
  useEffect(() => {
    const update = () => {
      setRoute(parseHash(window.location.hash));
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return route;
}
