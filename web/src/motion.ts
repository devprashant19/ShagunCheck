import { useEffect, useRef, useState } from "react";

export function reducedMotion(): boolean {
  return (
    typeof window !== "undefined" &&
    !!window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

export function useCountUp(target: number | null | undefined, ms = 700): number | null {
  const [value, setValue] = useState<number | null>(target ?? null);
  const from = useRef<number>(0);

  useEffect(() => {
    if (target == null) {
      setValue(null);
      return;
    }
    const start = from.current;
    if (start === target || reducedMotion()) {
      setValue(target);
      from.current = target;
      return;
    }
    const t0 = performance.now();
    let raf = 0;
    const step = (t: number) => {
      const p = Math.min(1, (t - t0) / ms);
      const eased = 1 - Math.pow(1 - p, 3);
      setValue(start + (target - start) * eased);
      if (p < 1) raf = requestAnimationFrame(step);
      else from.current = target;
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target, ms]);

  return value;
}

export function useScrolled(px = 12): boolean {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > px);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, [px]);
  return scrolled;
}

export function useReveal(root: React.RefObject<HTMLElement | null>): void {
  useEffect(() => {
    const el = root.current;
    if (!el) return;
    const noAnim = typeof IntersectionObserver === "undefined" || reducedMotion();
    const io = noAnim
      ? null
      : new IntersectionObserver(
          (entries) => {
            for (const e of entries) {
              if (e.isIntersecting) {
                e.target.classList.add("in");
                io?.unobserve(e.target);
              }
            }
          },
          { rootMargin: "0px 0px -2% 0px", threshold: 0.01 }
        );
    const scan = () => {
      const nodes = Array.from(el.querySelectorAll<HTMLElement>(".reveal:not(.in)"));
      nodes.forEach((n) => {
        if (noAnim) n.classList.add("in");
        else io?.observe(n);
      });
    };
    scan();
    const mo = new MutationObserver(scan);
    mo.observe(el, { childList: true, subtree: true });
    return () => {
      mo.disconnect();
      io?.disconnect();
    };
  }, [root]);
}

export function useNavIndicator(nav: React.RefObject<HTMLElement | null>, active: string): void {
  useEffect(() => {
    const el = nav.current;
    if (!el) return;
    const measure = () => {
      const a = el.querySelector<HTMLElement>(`a[data-key="${active}"]`);
      if (!a) return;
      el.style.setProperty("--ind-x", `${a.offsetLeft}px`);
      el.style.setProperty("--ind-w", `${a.offsetWidth}px`);
    };
    measure();
    const raf = requestAnimationFrame(measure);
    document.fonts?.ready?.then(measure);
    window.addEventListener("resize", measure);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", measure);
    };
  }, [nav, active]);
}
