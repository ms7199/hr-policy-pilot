import type { ReactNode, SVGProps } from "react";

import { delay } from "./delay";

/**
 * Drawing kit for the story scenes: single-weight ink lines on paper.
 * Colours come from the theme tokens, so the drawings follow light and dark mode.
 */

/** A line that draws itself in when the scene enters view. */
export function Line({
  d,
  at = 0,
  ...rest
}: { d: string; at?: number } & SVGProps<SVGPathElement>) {
  return (
    <path
      d={d}
      pathLength={1}
      className="ink-draw"
      style={delay(at)}
      fill="none"
      stroke="var(--ink)"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      {...rest}
    />
  );
}

/** A paper-filled shape with an ink outline that fades in. */
export function Paper({ d, at = 0 }: { d: string; at?: number }) {
  return (
    <path
      d={d}
      className="ink-fade"
      style={delay(at)}
      fill="var(--sheet)"
      stroke="var(--ink)"
      strokeWidth={1.4}
      strokeLinejoin="round"
    />
  );
}

/** Wraps a scene: fixed viewBox, accessible title, scales to its column. */
export function Scene({ title, children }: { title: string; children: ReactNode }) {
  return (
    <svg viewBox="0 0 400 260" role="img" className="h-auto w-full" aria-label={title}>
      <title>{title}</title>
      {children}
    </svg>
  );
}

/** A small sheet of paper with text lines, used for PDFs and message slips. */
export function Sheet({
  x,
  y,
  w = 34,
  h = 44,
  rotate = 0,
  at = 0,
  label,
  lines = 3,
  className = "ink-drop",
}: {
  x: number;
  y: number;
  w?: number;
  h?: number;
  rotate?: number;
  at?: number;
  label?: string;
  lines?: number;
  className?: string;
}) {
  return (
    <g className={className} style={delay(at, { "--r": `${rotate}deg` })}>
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx={1.5}
        fill="var(--sheet)"
        stroke="var(--ink)"
        strokeWidth={1.2}
      />
      {label && (
        <text
          x={x + 4}
          y={y + 9}
          fontFamily="var(--font-mono)"
          fontSize={5.5}
          fill="var(--ink-muted)"
        >
          {label}
        </text>
      )}
      {Array.from({ length: lines }, (_, i) => (
        <line
          key={i}
          x1={x + 4}
          x2={x + w - (i === lines - 1 ? 12 : 4)}
          y1={y + 16 + i * 7}
          y2={y + 16 + i * 7}
          stroke="var(--rule-strong)"
          strokeWidth={1.2}
        />
      ))}
    </g>
  );
}

/**
 * A person seated on a chair, facing right, with one forearm on the desk.
 * (sx, sy) is the front edge of the seat. Hair style tells Aarav and Meera apart.
 */
export function SeatedPerson({
  sx,
  sy,
  hair,
  at = 0,
}: {
  sx: number;
  sy: number;
  hair: "short" | "long";
  at?: number;
}) {
  const hx = sx - 18;
  const hy = sy - 92;
  return (
    <g>
      {/* chair */}
      <Line
        d={`M${sx - 48} ${sy} H${sx + 2} M${sx - 44} ${sy} L${sx - 54} ${sy - 62} M${sx - 40} ${sy} L${sx - 44} ${sy + 48} M${sx - 2} ${sy} L${sx + 2} ${sy + 48}`}
        at={at}
      />
      {/* torso */}
      <path
        d={`M${sx - 38} ${sy - 2} C${sx - 40} ${sy - 34} ${sx - 34} ${sy - 58} ${sx - 24} ${sy - 66} L${sx - 10} ${sy - 66} C${sx + 2} ${sy - 58} ${sx + 6} ${sy - 36} ${sx + 4} ${sy - 2} Z`}
        className="ink-fade"
        style={delay(at + 0.3)}
        fill="var(--sheet)"
        stroke="var(--ink)"
        strokeWidth={1.6}
        strokeLinejoin="round"
      />
      {/* neck + head */}
      <Line d={`M${hx} ${hy + 15} V${hy + 26}`} at={at + 0.4} />
      <circle
        cx={hx}
        cy={hy}
        r={15}
        className="ink-fade"
        style={delay(at + 0.4)}
        fill="var(--sheet)"
        stroke="var(--ink)"
        strokeWidth={1.6}
      />
      {/* eye + nose hint, facing right */}
      <Line
        d={`M${hx + 7} ${hy - 2} v1.5 M${hx + 15} ${hy + 1} l3 4 l-3 1`}
        at={at + 0.8}
        strokeWidth={1.4}
      />
      {/* hair */}
      {hair === "short" ? (
        <Line
          d={`M${hx - 15} ${hy + 2} C${hx - 17} ${hy - 16} ${hx - 2} ${hy - 22} ${hx + 9} ${hy - 15} C${hx + 13} ${hy - 12} ${hx + 15} ${hy - 7} ${hx + 14} ${hy - 4} M${hx - 6} ${hy - 13} C${hx - 2} ${hy - 8} ${hx + 4} ${hy - 8} ${hx + 8} ${hy - 12}`}
          at={at + 0.6}
        />
      ) : (
        <Line
          d={`M${hx + 13} ${hy - 6} C${hx + 8} ${hy - 22} ${hx - 14} ${hy - 22} ${hx - 16} ${hy - 2} C${hx - 18} ${hy + 14} ${hx - 14} ${hy + 26} ${hx - 22} ${hy + 34} M${hx - 6} ${hy - 15} C${hx - 2} ${hy - 6} ${hx - 10} ${hy + 6} ${hx - 9} ${hy + 18}`}
          at={at + 0.6}
        />
      )}
      {/* arm resting forward on the desk */}
      <Line
        d={`M${sx - 14} ${sy - 56} C${sx - 4} ${sy - 40} ${sx + 6} ${sy - 30} ${sx + 34} ${sy - 30}`}
        at={at + 0.5}
      />
      {/* legs: thigh under the desk, shin down, foot */}
      <Line
        d={`M${sx - 34} ${sy - 4} C${sx - 10} ${sy - 2} ${sx + 18} ${sy - 4} ${sx + 30} ${sy - 2} L${sx + 34} ${sy + 44} H${sx + 48}`}
        at={at + 0.2}
      />
    </g>
  );
}

/** Desk with a laptop seen from the side. (x, y) is the desk's left top corner. */
export function Desk({
  x,
  y,
  w,
  at = 0,
  laptop = true,
}: {
  x: number;
  y: number;
  w: number;
  at?: number;
  laptop?: boolean;
}) {
  return (
    <g>
      <Line
        d={`M${x} ${y} H${x + w} M${x + 10} ${y} V${y + 78} M${x + w - 10} ${y} V${y + 78}`}
        at={at}
      />
      {laptop && (
        <Line
          d={`M${x + 16} ${y - 2} H${x + 70} L${x + 82} ${y - 46}`}
          at={at + 0.4}
          strokeWidth={2}
        />
      )}
    </g>
  );
}
