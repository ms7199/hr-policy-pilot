import { useState } from "react";
import { Link, useParams } from "react-router";
import { toast } from "sonner";

import { ApiError } from "@/api/errors";
import { countryName } from "@/auth/schemas";
import { CopyField } from "@/components/CopyField";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";
import { useEmployee, useReissueInvite, useUpdateEmployee } from "@/employees/api";
import type { Employee, EmployeeRole } from "@/employees/api";
import { StatusPill } from "@/employees/StatusPill";
import { formatDate, formatDateTime, formatRelative } from "@/lib/format";

import { useAccount } from "../useAccount";

function Details({ employee }: { employee: Employee }) {
  const rows: [string, string | null][] = [
    ["Employee code", employee.emp_code],
    ["Country", countryName(employee.country)],
    ["Office", employee.office],
    ["Department", employee.department],
    ["Designation", employee.designation],
    ["Grade", employee.grade],
    ["Joined", employee.date_of_joining ? formatDate(employee.date_of_joining) : null],
    ["Employment", employee.employment_type],
    ["Employment status", employee.employment_status],
    ["Work arrangement", employee.work_arrangement],
    ["Last login", formatRelative(employee.last_login_at)],
    ["Added", formatDate(employee.created_at)],
  ];
  return (
    <dl className="border-t border-ink">
      {rows
        .filter((row): row is [string, string] => Boolean(row[1]))
        .map(([label, value]) => (
          <div
            key={label}
            className="grid grid-cols-[10rem_1fr] gap-4 border-b border-rule py-3 text-[15px]"
          >
            <dt className="text-ink-muted">{label}</dt>
            <dd className="min-w-0 break-words">{value}</dd>
          </div>
        ))}
      {employee.manager_id && (
        <div className="grid grid-cols-[10rem_1fr] gap-4 border-b border-rule py-3 text-[15px]">
          <dt className="text-ink-muted">Manager</dt>
          <dd>
            <Link
              to={`/app/employees/${employee.manager_id}`}
              className="text-ledger underline underline-offset-4"
            >
              View manager
            </Link>
          </dd>
        </div>
      )}
    </dl>
  );
}

function RoleControl({ employee }: { employee: Employee }) {
  const update = useUpdateEmployee(employee.id);
  const [role, setRole] = useState<EmployeeRole>(employee.role);
  const changed = role !== employee.role;
  return (
    <section aria-labelledby="role-title" className="border-b border-rule pb-6">
      <h2 id="role-title" className="font-serif text-lg font-medium">
        Access
      </h2>
      <p className="mt-1 text-sm text-ink-muted">
        HR admins can manage policies and people. Employees can ask questions.
      </p>
      <fieldset className="mt-4 grid gap-2">
        <legend className="sr-only">Role</legend>
        {(
          [
            ["employee", "Employee"],
            ["hr_admin", "HR admin"],
          ] as const
        ).map(([value, label]) => (
          <label key={value} className="flex cursor-pointer items-center gap-2.5 text-[15px]">
            <input
              type="radio"
              name="role"
              value={value}
              checked={role === value}
              onChange={() => {
                setRole(value);
              }}
              className="size-4 accent-[var(--ledger)]"
            />
            {label}
          </label>
        ))}
      </fieldset>
      {update.isError && (
        <div className="mt-4">
          <FormAlert error={update.error} />
        </div>
      )}
      <Button
        size="sm"
        className="mt-4"
        disabled={!changed || update.isPending}
        onClick={() => {
          update.mutate(
            { role },
            {
              onSuccess: (saved) => {
                toast.success(
                  `${saved.full_name} is now ${saved.role === "hr_admin" ? "an HR admin" : "an employee"}.`,
                );
              },
            },
          );
        }}
      >
        {update.isPending ? "Saving…" : "Save access"}
      </Button>
    </section>
  );
}

function AccountControl({ employee }: { employee: Employee }) {
  const update = useUpdateEmployee(employee.id);
  const reissue = useReissueInvite(employee.id);
  const [confirming, setConfirming] = useState(false);
  const firstName = employee.full_name.split(" ")[0] ?? employee.full_name;

  if (employee.status === "invited") {
    return (
      <section aria-labelledby="account-title">
        <h2 id="account-title" className="font-serif text-lg font-medium">
          Invite
        </h2>
        <p className="mt-1 text-sm text-ink-muted">
          {firstName} hasn't set a password yet. A new link replaces any earlier one.
        </p>
        {reissue.data ? (
          <div className="mt-4 grid gap-2">
            <CopyField label="New invite link" value={reissue.data.invite_url} />
            <p className="text-[13px] text-ink-muted">
              Works until {formatDateTime(reissue.data.expires_at)}. Shown only once.
            </p>
          </div>
        ) : (
          <>
            {reissue.isError && (
              <div className="mt-4">
                <FormAlert error={reissue.error} />
              </div>
            )}
            <Button
              size="sm"
              variant="quiet"
              className="mt-4"
              disabled={reissue.isPending}
              onClick={() => {
                reissue.mutate();
              }}
            >
              {reissue.isPending ? "Creating link…" : "Create a new invite link"}
            </Button>
          </>
        )}
      </section>
    );
  }

  const disabled = employee.status === "disabled";
  return (
    <section aria-labelledby="account-title">
      <h2 id="account-title" className="font-serif text-lg font-medium">
        Account
      </h2>
      <p className="mt-1 text-sm text-ink-muted">
        {disabled
          ? `${firstName} can't log in. Re-enable the account to give access back.`
          : `Disabling logs ${firstName} out straight away and blocks new logins. Nothing is deleted.`}
      </p>
      {update.isError && (
        <div className="mt-4">
          <FormAlert error={update.error} />
        </div>
      )}
      {disabled ? (
        <Button
          size="sm"
          variant="quiet"
          className="mt-4"
          disabled={update.isPending}
          onClick={() => {
            update.mutate(
              { status: "active" },
              { onSuccess: () => toast.success(`${firstName} can log in again.`) },
            );
          }}
        >
          {update.isPending ? "Saving…" : "Re-enable account"}
        </Button>
      ) : confirming ? (
        <div
          className="mt-4 grid gap-3 border-l-2 border-danger pl-4"
          role="group"
          aria-label="Confirm"
        >
          <p className="text-[15px]">Disable {employee.full_name}'s account?</p>
          <div className="flex gap-3">
            <Button
              size="sm"
              variant="danger"
              disabled={update.isPending}
              onClick={() => {
                update.mutate(
                  { status: "disabled" },
                  {
                    onSuccess: () => {
                      setConfirming(false);
                      toast.success(`${firstName}'s account is disabled.`);
                    },
                  },
                );
              }}
            >
              {update.isPending ? "Disabling…" : "Yes, disable"}
            </Button>
            <Button
              size="sm"
              variant="quiet"
              onClick={() => {
                setConfirming(false);
              }}
            >
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <Button
          size="sm"
          variant="danger"
          className="mt-4"
          onClick={() => {
            setConfirming(true);
          }}
        >
          Disable account
        </Button>
      )}
    </section>
  );
}

export default function EmployeeDetailPage() {
  const { employeeId = "" } = useParams();
  const me = useAccount();
  const query = useEmployee(employeeId);
  const back = (
    <Link
      to="/app/employees"
      className="font-mono text-xs text-ink-muted no-underline hover:text-ink"
    >
      ← Employees
    </Link>
  );

  if (query.isPending) {
    return (
      <div>
        {back}
        <p role="status" className="mt-6 font-mono text-sm text-ink-muted">
          Loading…
        </p>
      </div>
    );
  }
  if (query.isError) {
    const notFound =
      query.error instanceof ApiError && (query.error.status === 404 || query.error.status === 422);
    return (
      <div className="max-w-[560px]">
        {back}
        <div className="mt-6">
          {notFound ? (
            <FormAlert>We couldn't find this employee in your company.</FormAlert>
          ) : (
            <FormAlert error={query.error} />
          )}
        </div>
      </div>
    );
  }

  const employee = query.data;
  const isMe = employee.id === me.id;

  return (
    <div>
      {back}
      <div className="mt-4 flex flex-wrap items-baseline gap-x-5 gap-y-2">
        <h1 className="font-serif text-[2.6rem] leading-[1.05] font-medium tracking-[-0.02em]">
          {employee.full_name}
        </h1>
        <StatusPill status={employee.status} />
      </div>
      <p className="mt-2 font-mono text-[13px] text-ink-muted">
        {employee.email} · {employee.role === "hr_admin" ? "HR admin" : "Employee"}
        {employee.designation && ` · ${employee.designation}`}
      </p>

      <div className="mt-10 grid gap-12 lg:grid-cols-[7fr_5fr] lg:gap-16">
        <Details employee={employee} />
        <div className="grid content-start gap-8">
          {isMe ? (
            <FormAlert tone="info">
              This is you. You can't remove your own admin access or disable your own account.
            </FormAlert>
          ) : (
            <>
              <RoleControl key={employee.role} employee={employee} />
              <AccountControl employee={employee} />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
