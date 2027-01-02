export const GA_MEASUREMENT_ID = "G-HL9MPBDDRB";
export const SECTION_VIEW_THRESHOLD = 0.35;

export const LANDING_SECTION_IDS = [
  "hero",
  "trust-line",
  "tells",
  "how-it-works",
  "promise-strip",
  "features",
  "showcase",
  "numbers",
  "comparison",
  "faq",
  "final-cta",
  "footer",
] as const;

export type LandingSectionId = (typeof LANDING_SECTION_IDS)[number];

export type CtaPlace =
  | "nav"
  | "hero"
  | "features"
  | "showcase"
  | "final-cta"
  | "hero_github"
  | "footer_github";

type GtagFn = {
  (command: "event", eventName: "cta_click", params: { place: CtaPlace }): void;
  (command: "event", eventName: "section_view", params: { section_id: LandingSectionId }): void;
  (command: string, ...args: unknown[]): void;
};

declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: GtagFn;
  }
}

const seenSections = new Set<LandingSectionId>();

export function isLandingSectionId(value: string): value is LandingSectionId {
  return (LANDING_SECTION_IDS as readonly string[]).includes(value);
}

export function trackCtaClick(place: CtaPlace): void {
  window.gtag?.("event", "cta_click", { place });
}

export function trackSectionView(sectionId: LandingSectionId): void {
  if (seenSections.has(sectionId)) return;
  seenSections.add(sectionId);
  window.gtag?.("event", "section_view", { section_id: sectionId });
}

export function resetSectionViewsForTests(): void {
  seenSections.clear();
}

export function sectionIsVisibleEnough(
  entry: Pick<
    IntersectionObserverEntry,
    "isIntersecting" | "intersectionRatio" | "intersectionRect" | "boundingClientRect"
  >,
  viewportHeight: number,
): boolean {
  if (!entry.isIntersecting) return false;
  if (entry.intersectionRatio >= SECTION_VIEW_THRESHOLD) return true;
  const visibleTarget = Math.min(entry.boundingClientRect.height, viewportHeight);
  return visibleTarget > 0 && entry.intersectionRect.height >= visibleTarget * SECTION_VIEW_THRESHOLD;
}

export function observeLandingSections(): () => void {
  if (!("IntersectionObserver" in window)) {
    return () => undefined;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      const viewportHeight = window.innerHeight || 800;
      for (const entry of entries) {
        const sectionId = entry.target.id;
        if (!isLandingSectionId(sectionId) || !sectionIsVisibleEnough(entry, viewportHeight)) {
          continue;
        }
        trackSectionView(sectionId);
        observer.unobserve(entry.target);
      }
    },
    { threshold: [0, SECTION_VIEW_THRESHOLD] },
  );

  for (const sectionId of LANDING_SECTION_IDS) {
    const node = document.getElementById(sectionId);
    if (node) observer.observe(node);
  }

  return () => observer.disconnect();
}
