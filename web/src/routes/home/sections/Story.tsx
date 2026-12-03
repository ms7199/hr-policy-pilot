import { Part } from "@/components/layout/Part";
import { useInView } from "@/hooks/useInView";
import { cn } from "@/lib/cn";

import { SCENES } from "../content";
import type { Scene } from "../content";
import { delay } from "../illustrations/delay";
import { StoryIllustration } from "../illustrations/StoryScenes";

function StoryScene({ scene, index }: { scene: Scene; index: number }) {
  const [ref, inView] = useInView<HTMLLIElement>({ threshold: 0.35 });
  const flip = index % 2 === 1;
  return (
    <li
      ref={ref}
      data-in-view={inView}
      className="grid items-center gap-8 border-b border-rule py-12 first:pt-0 last:border-b-0 md:grid-cols-2 md:gap-16"
    >
      <div className={cn("max-w-[520px]", flip && "md:order-2 md:justify-self-end")}>
        <StoryIllustration id={scene.id} />
      </div>
      <div className={cn("rise", flip && "md:order-1")} style={delay(0.3)}>
        <p className="font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted">
          {index + 1} / {SCENES.length} · {scene.kicker}
        </p>
        <h3 className="mt-3 max-w-[20ch] font-serif text-[clamp(1.5rem,2.6vw,2.1rem)] font-medium leading-[1.15] tracking-[-0.01em]">
          {scene.title}
        </h3>
        <p className="mt-4 max-w-[46ch] text-ink-muted">{scene.body}</p>
      </div>
    </li>
  );
}

export function Story() {
  return (
    <Part
      id="story"
      no="1"
      label="Why this exists"
      title="Policies are easy to publish and hard to find."
      lede="A short story from the demo company, Zentrova Technologies. The people are made up; the policies and numbers are the real test data."
    >
      <ol>
        {SCENES.map((scene, i) => (
          <StoryScene key={scene.id} scene={scene} index={i} />
        ))}
      </ol>
    </Part>
  );
}
