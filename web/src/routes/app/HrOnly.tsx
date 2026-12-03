import { Link, Outlet } from "react-router";

import { useAccount } from "./useAccount";

/**
 * HR-admin pages. Employees who open one get a plain explanation; the API refuses
 * them anyway (403), this just avoids showing an empty screen.
 */
export function HrOnly() {
  const me = useAccount();
  if (me.role !== "hr_admin") {
    return (
      <div className="max-w-[560px]">
        <p className="font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted">HR only</p>
        <h1 className="mt-3 font-serif text-[2.2rem] leading-tight font-medium tracking-[-0.02em]">
          This part is for your HR team.
        </h1>
        <p className="mt-4 text-ink-muted">Ask HR if you think you should have access.</p>
        <Link
          to="/app"
          className="mt-6 inline-block font-medium text-ledger underline underline-offset-4"
        >
          Back to home
        </Link>
      </div>
    );
  }
  return <Outlet context={me} />;
}
