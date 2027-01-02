import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  LANDING_SECTION_IDS,
  observeLandingSections,
  resetSectionViewsForTests,
  sectionIsVisibleEnough,
  trackCtaClick,
  trackSectionView,
} from "./analytics";

type ObserverCallback = (entries: IntersectionObserverEntry[]) => void;

class FakeIntersectionObserver {
  static instances: FakeIntersectionObserver[] = [];
  readonly callback: ObserverCallback;
  readonly observed = new Set<Element>();
  disconnected = false;

  constructor(callback: ObserverCallback) {
    this.callback = callback;
    FakeIntersectionObserver.instances.push(this);
  }

  observe(node: Element): void {
    this.observed.add(node);
  }

  unobserve(node: Element): void {
    this.observed.delete(node);
  }

  disconnect(): void {
    this.disconnected = true;
    this.observed.clear();
  }
}

function entry(
  partial: Partial<IntersectionObserverEntry> & {
    height?: number;
    visibleHeight?: number;
  },
): IntersectionObserverEntry {
  const height = partial.height ?? 400;
  const visibleHeight = partial.visibleHeight ?? height;
  return {
    isIntersecting: partial.isIntersecting ?? true,
    intersectionRatio: partial.intersectionRatio ?? visibleHeight / height,
    intersectionRect: { height: visibleHeight } as DOMRectReadOnly,
    boundingClientRect: { height } as DOMRectReadOnly,
    target: partial.target ?? document.createElement("section"),
  } as IntersectionObserverEntry;
}

describe("landing analytics", () => {
  const gtag = vi.fn();

  beforeEach(() => {
    resetSectionViewsForTests();
    gtag.mockReset();
    window.gtag = gtag;
    FakeIntersectionObserver.instances = [];
    vi.stubGlobal("IntersectionObserver", FakeIntersectionObserver);
  });

  afterEach(() => {
    resetSectionViewsForTests();
    vi.unstubAllGlobals();
    document.body.innerHTML = "";
    delete window.gtag;
  });

  it("sends cta_click with the registered place parameter", () => {
    trackCtaClick("hero");
    expect(gtag).toHaveBeenCalledWith("event", "cta_click", { place: "hero" });
    trackCtaClick("hero_aha");
    expect(gtag).toHaveBeenCalledWith("event", "cta_click", { place: "hero_aha" });
  });

  it("sends section_view at most once per section per page load", () => {
    trackSectionView("hero");
    trackSectionView("hero");
    trackSectionView("faq");
    expect(gtag).toHaveBeenCalledTimes(2);
    expect(gtag).toHaveBeenNthCalledWith(1, "event", "section_view", { section_id: "hero" });
    expect(gtag).toHaveBeenNthCalledWith(2, "event", "section_view", { section_id: "faq" });
  });

  it("counts a tall section once 35% of the viewport is filled", () => {
    expect(
      sectionIsVisibleEnough(entry({ height: 3000, visibleHeight: 200, intersectionRatio: 0.07 }), 800),
    ).toBe(false);
    expect(
      sectionIsVisibleEnough(entry({ height: 3000, visibleHeight: 280, intersectionRatio: 0.09 }), 800),
    ).toBe(true);
  });

  it("observes every landing section and fires section_view once", () => {
    document.body.innerHTML = LANDING_SECTION_IDS.map((id) => `<section id="${id}"></section>`).join("");
    const stop = observeLandingSections();
    const observer = FakeIntersectionObserver.instances[0];
    expect(observer?.observed.size).toBe(LANDING_SECTION_IDS.length);

    const hero = document.getElementById("hero");
    expect(hero).not.toBeNull();
    observer?.callback([
      entry({
        target: hero ?? undefined,
        intersectionRatio: 0.5,
        height: 400,
        visibleHeight: 200,
      }),
    ]);
    observer?.callback([
      entry({
        target: hero ?? undefined,
        intersectionRatio: 0.8,
        height: 400,
        visibleHeight: 320,
      }),
    ]);

    expect(gtag).toHaveBeenCalledTimes(1);
    expect(gtag).toHaveBeenCalledWith("event", "section_view", { section_id: "hero" });
    expect(observer?.observed.has(hero as Element)).toBe(false);

    stop();
    expect(observer?.disconnected).toBe(true);
  });
});
