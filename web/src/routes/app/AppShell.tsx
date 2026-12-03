import { Link, NavLink, Outlet } from "react-router";

import { ROLE_LABEL, useLogout, useMe } from "@/auth/hooks";
import type { Role } from "@/auth/hooks";
import { useSession } from "@/auth/session";
import { Wordmark } from "@/components/brand/Wordmark";
import { FormAlert } from "@/components/form/FormAlert";
import { Container } from "@/components/layout/Container";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";

interface NavItem {
  label: string;
  to?: string;
  roles: readonly Role[];
}

/** Items without a link are on the way and shown as "soon". */
const NAV: readonly NavItem[] = [
  { label: "Home", to: "/app", roles: ["employee", "hr_admin"] },
  { label: "Ask a question", roles: ["employee", "hr_admin"] },
  { label: "Policy documents", roles: ["hr_admin"] },
  { label: "Employees", to: "/app/employees", roles: ["hr_admin"] },
  { label: "Profile", to: "/app/profile", roles: ["employee", "hr_admin"] },
];

export function AppShell() {
  const me = useMe();
  const account = me.data;
  const session = useSession();
  const logout = useLogout();

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 border-b border-rule bg-paper">
        <Container className="flex h-16 items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-4">
            <Link to="/app" aria-label="PolicyPilot, app home" className="no-underline">
              <Wordmark />
            </Link>
            {me.data && (
              <span className="hidden truncate border-l border-rule pl-4 font-mono text-xs text-ink-muted sm:inline">
                {me.data.company.name}
              </span>
            )}
          </div>
          <div className="flex items-center gap-3">
            {me.data && (
              <span className="hidden text-right leading-tight md:block">
                <span className="block text-sm font-medium">{me.data.full_name}</span>
                <span className="block font-mono text-[11px] text-ink-muted">
                  {ROLE_LABEL[me.data.role]}
                  {session?.demo && " · demo"}
                </span>
              </span>
            )}
            <ThemeToggle />
            <Button
              variant="quiet"
              size="sm"
              onClick={() => {
                void logout();
              }}
            >
              Log out
            </Button>
          </div>
        </Container>
        {account && (
          <Container>
            <nav aria-label="App" className="-mb-px flex gap-6 overflow-x-auto text-sm">
              {NAV.filter((item) => item.roles.includes(account.role)).map((item) =>
                item.to ? (
                  <NavLink
                    key={item.label}
                    to={item.to}
                    end={item.to === "/app"}
                    className={({ isActive }) =>
                      cn(
                        "shrink-0 border-b-2 py-3 no-underline transition-colors",
                        isActive
                          ? "border-ink font-medium text-ink"
                          : "border-transparent text-ink-muted hover:text-ink",
                      )
                    }
                  >
                    {item.label}
                  </NavLink>
                ) : (
                  <span
                    key={item.label}
                    aria-disabled="true"
                    className="flex shrink-0 items-center gap-2 border-b-2 border-transparent py-3 text-ink-muted"
                  >
                    {item.label}
                    <span className="rounded-full border border-dashed border-rule-strong px-1.5 py-px font-mono text-[10px]">
                      soon
                    </span>
                  </span>
                ),
              )}
            </nav>
          </Container>
        )}
      </header>

      <main className="flex-1 py-12 md:py-16">
        <Container>
          {me.isPending ? (
            <p className="font-mono text-sm text-ink-muted" role="status">
              Loading your account…
            </p>
          ) : me.isError ? (
            <div className="max-w-[520px] space-y-4">
              <FormAlert error={me.error} />
              <Button
                variant="quiet"
                size="sm"
                onClick={() => {
                  void me.refetch();
                }}
              >
                Try again
              </Button>
            </div>
          ) : (
            <Outlet context={me.data} />
          )}
        </Container>
      </main>
    </div>
  );
}
