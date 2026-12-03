import { Link } from "react-router";

import { useSession } from "@/auth/session";
import { Wordmark } from "@/components/brand/Wordmark";
import { Container } from "@/components/layout/Container";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Arrow } from "@/components/ui/Button";
import { buttonClasses } from "@/components/ui/buttonStyles";

const NAV = [
  { href: "#story", label: "Why" },
  { href: "#how", label: "How it works" },
  { href: "#try", label: "Try it" },
  { href: "#promises", label: "Promises" },
  { href: "#hr", label: "For HR" },
] as const;

export function SiteHeader() {
  const session = useSession();
  return (
    <header className="sticky top-0 z-30 border-b border-rule bg-paper">
      <Container className="flex h-16 items-center justify-between gap-6">
        <a href="#top" aria-label="PolicyPilot, back to top" className="no-underline">
          <Wordmark />
        </a>
        <div className="flex items-center gap-5 text-[14.5px] lg:gap-7">
          <nav aria-label="Sections" className="hidden items-center gap-6 lg:flex">
            {NAV.map((item) => (
              <a
                key={item.href}
                href={item.href}
                className="text-ink-muted no-underline transition-colors duration-150 hover:text-ink"
              >
                {item.label}
              </a>
            ))}
          </nav>
          <ThemeToggle />
          {session ? (
            <Link to="/app" className={buttonClasses("primary", "sm")}>
              Open PolicyPilot <Arrow />
            </Link>
          ) : (
            <>
              <Link
                to="/login"
                className="hidden text-ink no-underline hover:underline hover:underline-offset-4 sm:inline"
              >
                Log in
              </Link>
              <Link to="/signup" className={buttonClasses("quiet", "sm")}>
                Set up your company
              </Link>
            </>
          )}
        </div>
      </Container>
    </header>
  );
}
