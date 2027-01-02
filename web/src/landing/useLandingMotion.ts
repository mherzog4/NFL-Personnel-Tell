import { useEffect } from "react";
import { prefersReducedMotion } from "./openTell";

export function useLandingMotion(): void {
  useEffect(() => {
    const targets = document.querySelectorAll("[data-reveal], [data-reveal-row]");
    if (prefersReducedMotion() || !("IntersectionObserver" in window)) {
      targets.forEach((node) => node.classList.add("in"));
      return;
    }

    const loadEls = document.querySelectorAll('[data-reveal="load"]');
    const frame = window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        loadEls.forEach((node) => node.classList.add("in"));
      });
    });

    const scrollEls = document.querySelectorAll(
      '[data-reveal]:not([data-reveal="load"]), [data-reveal-row]',
    );
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            observer.unobserve(entry.target);
          }
        }
      },
      { threshold: 0.08, rootMargin: "0px 0px -36px 0px" },
    );
    scrollEls.forEach((node) => observer.observe(node));

    function revealVisibleOrAbove() {
      const vh = window.innerHeight || 800;
      scrollEls.forEach((node) => {
        const rect = node.getBoundingClientRect();
        if (rect.top <= vh + 40) {
          node.classList.add("in");
          observer.unobserve(node);
        }
      });
    }

    const onHashChange = () => {
      window.setTimeout(revealVisibleOrAbove, 60);
    };
    window.addEventListener("hashchange", onHashChange);

    return () => {
      window.cancelAnimationFrame(frame);
      observer.disconnect();
      window.removeEventListener("hashchange", onHashChange);
    };
  }, []);
}
