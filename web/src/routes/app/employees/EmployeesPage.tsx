import { useCallback, useEffect, useId, useState } from "react";
import { Link, useSearchParams } from "react-router";

import { countryName } from "@/auth/schemas";
import { inputClasses } from "@/components/form/fieldStyles";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";
import { buttonClasses } from "@/components/ui/buttonStyles";
import { PAGE_SIZE, useEmployees } from "@/employees/api";
import type { EmployeeFilters, EmployeeRole, EmployeeStatus } from "@/employees/api";
import { StatusPill } from "@/employees/StatusPill";
import { cn } from "@/lib/cn";
import { formatRelative } from "@/lib/format";

const SEARCH_DELAY_MS = 300;

const STATUS_OPTIONS = [
  { value: "", label: "Any status" },
  { value: "active", label: "Active" },
  { value: "invited", label: "Invited" },
  { value: "disabled", label: "Disabled" },
] as const;

const ROLE_OPTIONS = [
  { value: "", label: "Any role" },
  { value: "employee", label: "Employees" },
  { value: "hr_admin", label: "HR admins" },
] as const;

const COUNTRY_FILTERS = [
  { value: "", label: "Any country" },
  { value: "IN", label: "India" },
  { value: "GB", label: "United Kingdom" },
  { value: "AE", label: "United Arab Emirates" },
] as const;

const isStatus = (v: string): v is EmployeeStatus =>
  v === "active" || v === "invited" || v === "disabled";
const isRole = (v: string): v is EmployeeRole => v === "employee" || v === "hr_admin";

/** Filters live in the URL, so a filtered list can be bookmarked and Back works. */
function useFilters(): [EmployeeFilters, (next: Partial<EmployeeFilters>) => void] {
  const [params, setParams] = useSearchParams();
  const status = params.get("status") ?? "";
  const role = params.get("role") ?? "";
  const offset = Number(params.get("offset") ?? "0");
  const filters: EmployeeFilters = {
    q: params.get("q") ?? "",
    status: isStatus(status) ? status : "",
    role: isRole(role) ? role : "",
    country: params.get("country") ?? "",
    offset: Number.isInteger(offset) && offset > 0 ? offset : 0,
  };
  const update = useCallback(
    (next: Partial<EmployeeFilters>) => {
      setParams(
        (current) => {
          const out = new URLSearchParams(current);
          out.delete("offset"); // any filter change goes back to the first page
          for (const [key, value] of Object.entries(next)) {
            if (value === "" || value === 0) out.delete(key);
            else out.set(key, String(value));
          }
          return out;
        },
        { replace: true },
      );
    },
    [setParams],
  );
  return [filters, update];
}

function FilterSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: readonly { value: string; label: string }[];
  onChange: (value: string) => void;
}) {
  const id = useId();
  return (
    <div className="grid gap-1">
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => {
          onChange(e.target.value);
        }}
        className={cn(inputClasses(), "h-10 cursor-pointer text-sm")}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </div>
  );
}

export default function EmployeesPage() {
  const [filters, setFilters] = useFilters();
  const [search, setSearch] = useState(filters.q);
  const searchId = useId();
  const list = useEmployees(filters);

  // Search as you type, after a short pause.
  useEffect(() => {
    if (search === filters.q) return;
    const timer = setTimeout(() => {
      setFilters({ q: search.trim() });
    }, SEARCH_DELAY_MS);
    return () => {
      clearTimeout(timer);
    };
  }, [search, filters.q, setFilters]);

  const page = list.data;
  const filtered = Boolean(filters.q || filters.status || filters.role || filters.country);
  const from = page && page.total > 0 ? page.offset + 1 : 0;
  const to = page ? Math.min(page.offset + page.items.length, page.total) : 0;

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div>
          <p className="font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted">People</p>
          <h1 className="mt-3 font-serif text-[2.6rem] leading-[1.05] font-medium tracking-[-0.02em]">
            Employees
          </h1>
          <p className="mt-2 text-ink-muted" aria-live="polite">
            {page
              ? `${page.total.toLocaleString("en-GB")} ${filtered ? "matching" : "in total"}`
              : " "}
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link to="/app/employees/import" className={buttonClasses("quiet")}>
            Import from CSV
          </Link>
          <Link to="/app/employees/invite" className={buttonClasses("primary")}>
            Invite employee
          </Link>
        </div>
      </div>

      <div className="mt-8 grid gap-3 border-t border-ink pt-5 md:grid-cols-[2fr_1fr_1fr_1fr]">
        <div>
          <label htmlFor={searchId} className="sr-only">
            Search by name, email or employee code
          </label>
          <input
            id={searchId}
            type="search"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
            }}
            placeholder="Search name, email or code"
            className={cn(inputClasses(), "h-10 text-sm")}
          />
        </div>
        <FilterSelect
          label="Status"
          value={filters.status}
          options={STATUS_OPTIONS}
          onChange={(v) => {
            setFilters({ status: isStatus(v) ? v : "" });
          }}
        />
        <FilterSelect
          label="Role"
          value={filters.role}
          options={ROLE_OPTIONS}
          onChange={(v) => {
            setFilters({ role: isRole(v) ? v : "" });
          }}
        />
        <FilterSelect
          label="Country"
          value={filters.country}
          options={COUNTRY_FILTERS}
          onChange={(v) => {
            setFilters({ country: v });
          }}
        />
      </div>

      <div className="mt-6">
        {list.isError ? (
          <FormAlert error={list.error} />
        ) : !page ? (
          <p role="status" className="py-10 font-mono text-sm text-ink-muted">
            Loading employees…
          </p>
        ) : page.items.length === 0 ? (
          <div className="border-y border-rule py-12 text-center">
            <p className="font-serif text-xl">
              {filtered ? "No one matches these filters." : "No employees yet."}
            </p>
            {filtered ? (
              <Button
                variant="quiet"
                size="sm"
                className="mt-4"
                onClick={() => {
                  setSearch("");
                  setFilters({ q: "", status: "", role: "", country: "" });
                }}
              >
                Clear filters
              </Button>
            ) : (
              <p className="mt-2 text-ink-muted">Invite people one by one, or import a CSV.</p>
            )}
          </div>
        ) : (
          <div
            className={cn(
              "overflow-x-auto rounded-sm border border-rule-strong bg-sheet transition-opacity",
              list.isPlaceholderData && "opacity-60",
            )}
          >
            <table className="w-full min-w-[820px] border-collapse text-sm">
              <caption className="sr-only">Employees</caption>
              <thead className="sticky top-0 bg-sheet">
                <tr className="border-b border-rule text-left font-mono text-[11px] uppercase tracking-[0.06em] text-ink-muted">
                  <th scope="col" className="px-4 py-3 font-medium">
                    Name
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Code
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Role
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Country · office
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Department
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Status
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Last login
                  </th>
                </tr>
              </thead>
              <tbody>
                {page.items.map((e) => (
                  <tr key={e.id} className="border-b border-rule last:border-b-0 hover:bg-paper">
                    <td className="px-4 py-3">
                      <Link
                        to={`/app/employees/${e.id}`}
                        className="font-serif text-[15.5px] text-ink no-underline hover:underline hover:underline-offset-4"
                      >
                        {e.full_name}
                      </Link>
                      <span className="block font-mono text-[11.5px] text-ink-muted">
                        {e.email}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-[12.5px] whitespace-nowrap">
                      {e.emp_code ?? "—"}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {e.role === "hr_admin" ? "HR admin" : "Employee"}
                    </td>
                    <td className="px-4 py-3">
                      {countryName(e.country)}
                      {e.office && <span className="text-ink-muted"> · {e.office}</span>}
                    </td>
                    <td className="px-4 py-3 text-ink-muted">{e.department ?? "—"}</td>
                    <td className="px-4 py-3">
                      <StatusPill status={e.status} />
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-ink-muted">
                      {formatRelative(e.last_login_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {page && page.total > PAGE_SIZE && (
          <nav
            aria-label="Pages"
            className="mt-5 flex flex-wrap items-center justify-between gap-4 text-sm"
          >
            <span className="font-mono text-xs text-ink-muted">
              {from}–{to} of {page.total.toLocaleString("en-GB")}
            </span>
            <span className="flex gap-3">
              <Button
                variant="quiet"
                size="sm"
                disabled={page.offset === 0}
                onClick={() => {
                  setFilters({ offset: Math.max(0, page.offset - PAGE_SIZE) });
                }}
              >
                ← Previous
              </Button>
              <Button
                variant="quiet"
                size="sm"
                disabled={to >= page.total}
                onClick={() => {
                  setFilters({ offset: page.offset + PAGE_SIZE });
                }}
              >
                Next →
              </Button>
            </span>
          </nav>
        )}
      </div>
    </div>
  );
}
