import type { ComponentType } from "react";

import type { Scene as SceneData } from "../content";

import { delay } from "./delay";
import { Desk, Line, Paper, Scene, SeatedPerson, Sheet } from "./ink";

/*
 * Four scenes, 400 × 260 each. Floor at y = 218, desks at y = 140, seats at y = 170.
 * Animations are CSS classes from home.css, triggered by data-in-view on a parent.
 */

const FLOOR = "M16 218 H384";

// 14 policy PDFs piling up around Aarav's desk (one per Zentrova document).
const PDFS = [
  { x: 236, y: 40, r: -8 },
  { x: 274, y: 28, r: 6 },
  { x: 312, y: 46, r: -4 },
  { x: 348, y: 30, r: 9 },
  { x: 250, y: 92, r: 4 },
  { x: 290, y: 84, r: -6 },
  { x: 330, y: 92, r: 3 },
  { x: 214, y: 6, r: 10 },
  { x: 300, y: -2, r: -10 },
  { x: 336, y: 172, r: -3 },
  { x: 294, y: 172, r: 7 },
  { x: 252, y: 172, r: -9 },
  { x: 210, y: 172, r: 5 },
  { x: 356, y: 96, r: 8 },
] as const;

function PdfsScene() {
  return (
    <Scene title="Aarav at his desk, surrounded by fourteen policy PDFs, with a sticky note asking about carrying leave forward.">
      <Line d={FLOOR} />
      <Desk x={150} y={140} w={200} />
      <SeatedPerson sx={130} sy={170} hair="short" at={0.1} />
      {PDFS.map((p, i) => (
        <Sheet
          key={i}
          x={p.x}
          y={p.y}
          rotate={p.r}
          at={0.6 + i * 0.09}
          label={`ZT-HR-${String(i + 1).padStart(3, "0")}`}
        />
      ))}
      {/* sticky note with his question */}
      <g className="ink-drop" style={delay(2, { "--r": "-4deg" })}>
        <rect x={20} y={14} width={128} height={44} rx={1} fill="var(--marker)" />
        <text
          x={28}
          y={32}
          fontFamily="var(--font-serif)"
          fontStyle="italic"
          fontSize={11}
          fill="var(--ink)"
        >
          Can I carry leave
        </text>
        <text
          x={28}
          y={47}
          fontFamily="var(--font-serif)"
          fontStyle="italic"
          fontSize={11}
          fill="var(--ink)"
        >
          into next year?
        </text>
      </g>
    </Scene>
  );
}

const SLIP_TEXT = [
  "carry fwd?",
  "EL next year?",
  "leave lapse?",
  "how many EL?",
  "carry over?",
  "45 or 30?",
];

function QueueScene() {
  return (
    <Scene title="Meera at her desk in HR, with a growing pile of identical question slips and a tally reading forty.">
      <Line d={FLOOR} />
      <Desk x={150} y={140} w={200} />
      <SeatedPerson sx={130} sy={170} hair="long" at={0.1} />
      {/* the pile of slips, landing one by one */}
      {Array.from({ length: 9 }, (_, i) => (
        <g
          key={i}
          className="ink-drop"
          style={delay(0.7 + i * 0.16, { "--r": `${((i % 3) - 1) * 2}deg` })}
        >
          <rect
            x={250 + (i % 2) * 4}
            y={124 - i * 9}
            width={70}
            height={14}
            rx={1}
            fill="var(--sheet)"
            stroke="var(--ink)"
            strokeWidth={1.1}
          />
          <text
            x={256 + (i % 2) * 4}
            y={134 - i * 9}
            fontFamily="var(--font-mono)"
            fontSize={6.5}
            fill="var(--ink-muted)"
          >
            {SLIP_TEXT[i % SLIP_TEXT.length]}
          </text>
        </g>
      ))}
      {/* tally on the wall: forty marks in groups of five */}
      <g>
        {Array.from({ length: 8 }, (_, group) => {
          const gx = 240 + (group % 4) * 34;
          const gy = 6 + Math.floor(group / 4) * 22;
          const at = 0.8 + group * 0.18;
          return (
            <g key={group}>
              {Array.from({ length: 4 }, (_, k) => (
                <Line key={k} d={`M${gx + k * 5} ${gy} V${gy + 16}`} at={at} strokeWidth={1.3} />
              ))}
              <Line
                d={`M${gx - 3} ${gy + 13} L${gx + 19} ${gy + 3}`}
                at={at + 0.1}
                stroke="var(--redline)"
                strokeWidth={1.3}
              />
            </g>
          );
        })}
        <text
          x={240}
          y={240}
          fontFamily="var(--font-mono)"
          fontSize={9}
          fill="var(--ink-muted)"
          className="ink-fade"
          style={delay(2.4)}
        >
          same question · 40 times
        </text>
      </g>
    </Scene>
  );
}

function OldAnswerScene() {
  return (
    <Scene title="A forwarded email with Leave Policy version 2.1 saying 30 days, struck through in red and stamped superseded.">
      {/* the current policy, behind */}
      <Paper d="M226 40 H366 V214 H226 Z" at={0.1} />
      <text
        x={236}
        y={58}
        fontFamily="var(--font-mono)"
        fontSize={8}
        fill="var(--ink-muted)"
        className="ink-fade"
        style={delay(0.2)}
      >
        ZT-HR-002 · v3.0
      </text>
      {[78, 92, 106].map((y, i) => (
        <Line
          key={y}
          d={`M236 ${y} H${i === 2 ? 320 : 354}`}
          at={0.3}
          stroke="var(--rule-strong)"
        />
      ))}
      <rect
        x={234}
        y={118}
        width={98}
        height={18}
        className="ink-sweep"
        style={delay(2.6)}
        fill="var(--marker)"
      />
      <text
        x={238}
        y={131}
        fontFamily="var(--font-serif)"
        fontSize={12}
        fill="var(--ink)"
        className="ink-fade"
        style={delay(0.3)}
      >
        up to 45 days
      </text>
      {[152, 166, 180].map((y) => (
        <Line key={y} d={`M236 ${y} H350`} at={0.35} stroke="var(--rule-strong)" />
      ))}

      {/* the old forwarded email, in front */}
      <Paper d="M34 24 H214 V230 H34 Z" at={0.4} />
      <text
        x={46}
        y={46}
        fontFamily="var(--font-mono)"
        fontSize={8}
        fill="var(--ink-muted)"
        className="ink-fade"
        style={delay(0.5)}
      >
        Fwd: Fwd: leave rules
      </text>
      <text
        x={46}
        y={60}
        fontFamily="var(--font-mono)"
        fontSize={8}
        fill="var(--ink-muted)"
        className="ink-fade"
        style={delay(0.5)}
      >
        attached: Leave Policy v2.1
      </text>
      <Line d="M46 70 H202" at={0.6} stroke="var(--rule)" />
      {[88, 102].map((y) => (
        <Line key={y} d={`M46 ${y} H196`} at={0.7} stroke="var(--rule-strong)" />
      ))}
      <text
        x={46}
        y={132}
        fontFamily="var(--font-serif)"
        fontSize={14}
        fill="var(--ink)"
        className="ink-fade"
        style={delay(0.8)}
      >
        Carry forward: up to
      </text>
      <text
        x={46}
        y={150}
        fontFamily="var(--font-serif)"
        fontSize={14}
        fill="var(--ink)"
        className="ink-fade"
        style={delay(0.8)}
      >
        30 days.
      </text>
      {[172, 186].map((y) => (
        <Line key={y} d={`M46 ${y} H190`} at={0.9} stroke="var(--rule-strong)" />
      ))}
      {/* the red line strikes it out */}
      <Line
        d="M42 128 C90 122 150 126 206 122 M42 146 C70 143 92 145 112 142"
        at={1.6}
        stroke="var(--redline)"
        strokeWidth={2.2}
      />
      {/* SUPERSEDED stamp */}
      <g className="ink-stamp" style={delay(2.2)}>
        <rect
          x={66}
          y={190}
          width={124}
          height={28}
          rx={2}
          fill="none"
          stroke="var(--redline)"
          strokeWidth={1.8}
        />
        <text
          x={128}
          y={209}
          textAnchor="middle"
          fontFamily="var(--font-mono)"
          fontSize={11}
          fontWeight={500}
          letterSpacing={1.5}
          fill="var(--redline)"
        >
          SUPERSEDED
        </text>
      </g>
    </Scene>
  );
}

function AnswerScene() {
  return (
    <Scene title="Aarav reading an answer on his laptop: 45 days, with a footnote to section 5.1. Behind him, Meera's desk has an empty tray and a cup of tea.">
      <Line d={FLOOR} />
      {/* Meera in the background: small, relaxed, pile gone */}
      <g opacity={0.9}>
        <Line d="M300 128 H384 M308 128 V218 M378 128 V218" at={0.1} stroke="var(--ink-muted)" />
        {Array.from({ length: 4 }, (_, i) => (
          <rect
            key={i}
            x={338}
            y={114 - i * 8}
            width={36}
            height={8}
            className="ink-clear"
            style={delay(1.6 + i * 0.15)}
            fill="var(--sheet)"
            stroke="var(--ink-muted)"
            strokeWidth={1}
          />
        ))}
        {/* mug with steam */}
        <Line
          d="M314 126 V112 H328 V126 Z M328 115 C334 115 334 123 328 123"
          at={0.5}
          stroke="var(--ink-muted)"
        />
        <g className="ink-steam">
          <Line
            d="M318 106 C315 100 321 97 318 91 M324 106 C321 100 327 97 324 91"
            at={2.2}
            stroke="var(--ink-muted)"
            strokeWidth={1.2}
          />
        </g>
        <text
          x={300}
          y={238}
          fontFamily="var(--font-mono)"
          fontSize={7.5}
          fill="var(--ink-muted)"
          className="ink-fade"
          style={delay(2.4)}
        >
          Meera · tray empty
        </text>
      </g>

      {/* Aarav at his laptop */}
      <Desk x={150} y={140} w={130} />
      <SeatedPerson sx={130} sy={170} hair="short" at={0.1} />

      {/* the answer card rising from the laptop */}
      <g className="ink-drop" style={delay(0.9)}>
        <rect
          x={150}
          y={6}
          width={140}
          height={80}
          rx={2}
          fill="var(--sheet)"
          stroke="var(--ink)"
          strokeWidth={1.4}
        />
        <text x={160} y={22} fontFamily="var(--font-mono)" fontSize={7} fill="var(--ink-muted)">
          Answering for India
        </text>
        <rect
          x={158}
          y={30}
          width={74}
          height={20}
          className="ink-sweep"
          style={delay(1.8)}
          fill="var(--marker)"
        />
        <text
          x={162}
          y={45}
          fontFamily="var(--font-serif)"
          fontSize={16}
          fontWeight={500}
          fill="var(--ink)"
        >
          45 days.
        </text>
        <text x={226} y={38} fontFamily="var(--font-mono)" fontSize={8} fill="var(--ledger)">
          1
        </text>
        <line x1={160} x2={200} y1={60} y2={60} stroke="var(--rule-strong)" strokeWidth={1} />
        <text x={160} y={75} fontFamily="var(--font-mono)" fontSize={7} fill="var(--ink)">
          1 ZT-HR-002 v3.0 §5.1 pp.3–4
        </text>
      </g>
    </Scene>
  );
}

const SCENE_COMPONENTS: Record<SceneData["id"], ComponentType> = {
  pdfs: PdfsScene,
  queue: QueueScene,
  old: OldAnswerScene,
  answer: AnswerScene,
};

export function StoryIllustration({ id }: { id: SceneData["id"] }) {
  const Component = SCENE_COMPONENTS[id];
  return <Component />;
}
