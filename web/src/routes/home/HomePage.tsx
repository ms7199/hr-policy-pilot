import "./home.css";

import { Audiences } from "./sections/Audiences";
import { Countries } from "./sections/Countries";
import { Guarantees } from "./sections/Guarantees";
import { HowItWorks } from "./sections/HowItWorks";
import { HrDesk } from "./sections/HrDesk";
import { Opening } from "./sections/Opening";
import { SiteFooter } from "./sections/SiteFooter";
import { SiteHeader } from "./sections/SiteHeader";
import { Specimen } from "./sections/Specimen";
import { Story } from "./sections/Story";
import { TryIt } from "./sections/TryIt";

/** The public home page: what PolicyPilot does, why it matters, and who it helps. */
export default function HomePage() {
  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-sm focus:bg-ink focus:px-3 focus:py-2 focus:text-paper"
      >
        Skip to content
      </a>
      <SiteHeader />
      <main id="main">
        <Opening />
        <Story />
        <HowItWorks />
        <TryIt />
        <Specimen />
        <Countries />
        <Audiences />
        <Guarantees />
        <HrDesk />
      </main>
      <SiteFooter />
    </>
  );
}
