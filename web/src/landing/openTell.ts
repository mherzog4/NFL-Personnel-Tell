export interface OpenTellDetail {
  snapshot: string;
  tell: string;
}

export const OPEN_TELL_EVENT = "nfl-personnel-tell:open";

export function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function scrollToTells(): void {
  const target = document.getElementById("tells");
  target?.scrollIntoView({
    behavior: prefersReducedMotion() ? "auto" : "smooth",
    block: "start",
  });
}

export function tellAnalysisHref(detail: OpenTellDetail): string {
  const params = new URLSearchParams();
  params.set("snapshot", detail.snapshot);
  params.set("tell", detail.tell);
  return `?${params.toString()}#tells`;
}

export function requestOpenTell(detail: OpenTellDetail): void {
  window.dispatchEvent(new CustomEvent<OpenTellDetail>(OPEN_TELL_EVENT, { detail }));
  const next = `${window.location.pathname}${tellAnalysisHref(detail)}`;
  if (`${window.location.pathname}${window.location.search}${window.location.hash}` !== next) {
    window.history.replaceState(window.history.state, "", next);
  }
  scrollToTells();
}
