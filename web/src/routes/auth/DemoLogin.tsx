import { useNavigate } from "react-router";

import { useDemoLogin } from "@/auth/hooks";
import { FormAlert } from "@/components/form/FormAlert";
import { Arrow } from "@/components/ui/Button";
import { buttonClasses } from "@/components/ui/buttonStyles";
import { env } from "@/env";
import { cn } from "@/lib/cn";

const OPTIONS = [
  { role: "employee", label: "Try as an employee", note: "Aditya · Bengaluru, India" },
  { role: "hr_admin", label: "Try as HR", note: "Zentrova's HR admin" },
] as const;

/**
 * One-click logins into the Zentrova demo company. Hidden unless the build turns
 * them on (VITE_DEMO_LOGIN) and the API allows them (DEMO_LOGIN_ENABLED).
 */
export function DemoLogin({ layout = "stack" }: { layout?: "stack" | "inline" }) {
  const demo = useDemoLogin();
  const navigate = useNavigate();
  if (!env.VITE_DEMO_LOGIN) return null;

  return (
    <div>
      <div className={cn("flex gap-3", layout === "stack" ? "flex-col" : "flex-wrap")}>
        {OPTIONS.map((option) => {
          const pending = demo.isPending && demo.variables === option.role;
          return (
            <button
              key={option.role}
              type="button"
              disabled={demo.isPending}
              onClick={() => {
                demo.mutate(option.role, {
                  onSuccess: () => {
                    void navigate("/app");
                  },
                });
              }}
              className={cn(
                buttonClasses("quiet"),
                "h-auto justify-between py-3 text-left",
                layout === "stack" && "w-full",
              )}
            >
              <span className="grid gap-1">
                <span>{pending ? "Opening the demo…" : option.label}</span>
                <span className="font-mono text-[11px] font-normal text-ink-muted">
                  {option.note}
                </span>
              </span>
              <Arrow />
            </button>
          );
        })}
      </div>
      {demo.isError && (
        <div className="mt-4">
          <FormAlert error={demo.error} />
        </div>
      )}
    </div>
  );
}
