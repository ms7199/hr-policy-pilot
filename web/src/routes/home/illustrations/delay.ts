import type { CSSProperties } from "react";

/**
 * Inline style that sets the animation delay (--d) used by home.css,
 * plus any extra custom properties (e.g. --r for rotation, --w for bar width).
 */
export const delay = (seconds: number, extra?: Record<string, string>): CSSProperties =>
  ({ "--d": `${seconds}s`, ...extra }) as CSSProperties;
