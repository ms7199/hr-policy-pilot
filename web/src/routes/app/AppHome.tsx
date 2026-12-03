import { Link } from "react-router";

import type { Role } from "@/auth/hooks";
import { countryName } from "@/auth/schemas";
import { useSession } from "@/auth/session";
import { FormAlert } from "@/components/form/FormAlert";

import { AccountDetails } from "./AccountDetails";
import { useAccount } from "./useAccount";

const NEXT_UP: Record<Role, readonly { title: string; body: string; to?: string }[]> = {
  employee: [
    {
      title: "Ask a policy question",
      body: "Ask in plain words and get the answer for your country, with the policy section to check.",
    },
    {
      title: "Leave balance and requests",
      body: "See your balance and apply for leave, always with your confirmation first.",
    },
  ],
  hr_admin: [
    {
      title: "Policy documents",
      body: "Upload your policies, replace them with new versions and retire old ones.",
    },
    {
      title: "Employees",
      body: "Invite people one by one or from a spreadsheet, and manage who has access.",
      to: "/app/employees",
    },
    {
      title: "Ask a policy question",
      body: "Check what employees will see before they ask.",
    },
  ],
};

export default function AppHome() {
  const me = useAccount();
  const session = useSession();
  const firstName = me.full_name.split(" ")[0] ?? me.full_name;

  return (
    <div className="grid gap-14 lg:grid-cols-[7fr_5fr] lg:gap-20">
      <div>
        <p className="font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted">
          {me.company.name}
        </p>
        <h1 className="mt-3 font-serif text-[clamp(2.2rem,4.4vw,3.4rem)] leading-[1.05] font-medium tracking-[-0.02em]">
          Good to see you, {firstName}.
        </h1>
        <p className="mt-4 max-w-[52ch] text-[1.05rem] text-ink-muted">
          {me.role === "hr_admin"
            ? "This is where you'll keep your company's policies up to date and give your people access."
            : `Answers here follow the rules for ${countryName(me.country)}, plus those that apply to everyone.`}
        </p>

        {session?.demo && (
          <div className="mt-8 max-w-[56ch]">
            <FormAlert tone="info">
              You're in the demo company, Zentrova Technologies. The people and policies are made
              up.
            </FormAlert>
          </div>
        )}

        <h2 className="mt-14 mb-4 font-mono text-[11.5px] uppercase tracking-[0.06em] text-ink-muted">
          What you can do
        </h2>
        <ul className="border-t border-ink">
          {NEXT_UP[me.role].map((item) => (
            <li key={item.title} className="border-b border-rule py-5">
              <h3 className="flex flex-wrap items-center gap-3 font-serif text-xl font-medium">
                {item.to ? (
                  <Link to={item.to} className="text-ink underline-offset-4 hover:underline">
                    {item.title} →
                  </Link>
                ) : (
                  <>
                    {item.title}
                    <span className="rounded-full border border-dashed border-rule-strong px-2 py-0.5 font-mono text-[10.5px] font-normal text-ink-muted">
                      soon
                    </span>
                  </>
                )}
              </h3>
              <p className="mt-1 text-[15px] text-ink-muted">{item.body}</p>
            </li>
          ))}
        </ul>
      </div>

      <aside aria-labelledby="account-title" className="self-start">
        <h2
          id="account-title"
          className="mb-4 font-mono text-[11.5px] uppercase tracking-[0.06em] text-ink-muted"
        >
          Your account
        </h2>
        <AccountDetails me={me} />
        <Link
          to="/app/profile"
          className="mt-4 inline-block text-sm font-medium text-ledger underline underline-offset-4"
        >
          Profile and password
        </Link>
      </aside>
    </div>
  );
}
