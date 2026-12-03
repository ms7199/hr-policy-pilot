import { useEffect, useState } from "react";

interface Options {
  threshold?: number;
  rootMargin?: string;
}

const supported = (): boolean => typeof IntersectionObserver !== "undefined";

/**
 * Returns a callback ref and whether the element has entered the viewport.
 * Once true it stays true (animations play once). Without IntersectionObserver
 * (old browsers, tests) everything counts as in view, so content is never hidden.
 */
export function useInView<T extends Element>({
  threshold = 0.25,
  rootMargin = "0px",
}: Options = {}) {
  const [node, setNode] = useState<T | null>(null);
  const [inView, setInView] = useState(() => !supported());

  useEffect(() => {
    if (!node || inView) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setInView(true);
          observer.disconnect();
        }
      },
      { threshold, rootMargin },
    );
    observer.observe(node);
    return () => {
      observer.disconnect();
    };
  }, [node, inView, threshold, rootMargin]);

  return [setNode, inView] as const;
}
