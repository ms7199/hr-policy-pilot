import { useId, useState } from "react";
import type { SyntheticEvent } from "react";
import { Link } from "react-router";

import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";
import { buttonClasses } from "@/components/ui/buttonStyles";
import { useImportEmployees } from "@/employees/api";
import type { ImportResult } from "@/employees/api";
import { MAX_IMPORT_BYTES } from "@/employees/schemas";
import { formatDateTime } from "@/lib/format";

const REQUIRED = ["employee_id", "full_name", "work_email", "country"] as const;
const OPTIONAL = [
  "office",
  "department",
  "designation",
  "grade",
  "manager_id",
  "date_of_joining",
  "employment_type",
  "employment_status",
  "work_arrangement",
] as const;

function csvCell(value: string): string {
  return /[",\n]/.test(value) ? `"${value.replaceAll('"', '""')}"` : value;
}

/** Invite links for everyone just imported, as a CSV to send out or mail-merge. */
function downloadInvites(result: ImportResult): void {
  const lines = [
    "employee_id,work_email,invite_url",
    ...result.invites.map((i) => [i.emp_code ?? "", i.email, i.invite_url].map(csvCell).join(",")),
  ];
  const url = URL.createObjectURL(new Blob([lines.join("\n") + "\n"], { type: "text/csv" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "invite-links.csv";
  link.click();
  URL.revokeObjectURL(url);
}

function Result({ result, onAgain }: { result: ImportResult; onAgain: () => void }) {
  return (
    <div className="mt-8 grid gap-8">
      <dl className="grid grid-cols-3 border-t border-ink">
        {[
          ["Added", result.created],
          ["Already there", result.skipped_existing],
          ["Rows with problems", result.errors.length],
        ].map(([label, value]) => (
          <div key={label} className="flex flex-col border-b border-rule py-4 pr-4">
            <dt className="order-2 text-[13px] text-ink-muted">{label}</dt>
            <dd className="font-serif text-4xl font-medium">{value}</dd>
          </div>
        ))}
      </dl>

      {result.invites.length > 0 && (
        <section aria-labelledby="invites-title">
          <h2 id="invites-title" className="font-serif text-xl font-medium">
            Invite links
          </h2>
          <p className="mt-1 text-[15px] text-ink-muted">
            {result.invites.length} new{" "}
            {result.invites.length === 1 ? "person needs" : "people need"} a link to set their
            password. Links work until {formatDateTime(result.invites_expire_at)} and are shown only
            now.
          </p>
          <Button
            variant="quiet"
            className="mt-4"
            onClick={() => {
              downloadInvites(result);
            }}
          >
            Download invite links (CSV)
          </Button>
        </section>
      )}

      {result.errors.length > 0 && (
        <section aria-labelledby="errors-title">
          <h2 id="errors-title" className="font-serif text-xl font-medium text-redline">
            Rows that weren't imported
          </h2>
          <div className="mt-3 overflow-x-auto rounded-sm border border-rule-strong bg-sheet">
            <table className="w-full min-w-[480px] border-collapse text-sm">
              <thead>
                <tr className="border-b border-rule text-left font-mono text-[11px] uppercase tracking-[0.06em] text-ink-muted">
                  <th scope="col" className="px-4 py-2.5 font-medium">
                    Line
                  </th>
                  <th scope="col" className="px-4 py-2.5 font-medium">
                    Code
                  </th>
                  <th scope="col" className="px-4 py-2.5 font-medium">
                    Problem
                  </th>
                </tr>
              </thead>
              <tbody>
                {result.errors.map((e) => (
                  <tr key={`${e.row}-${e.error}`} className="border-b border-rule last:border-b-0">
                    <td className="px-4 py-2.5 font-mono text-[12.5px]">{e.row}</td>
                    <td className="px-4 py-2.5 font-mono text-[12.5px]">{e.emp_code ?? "—"}</td>
                    <td className="px-4 py-2.5">{e.error}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <div className="flex flex-wrap gap-3">
        <Link to="/app/employees" className={buttonClasses("primary")}>
          See employees
        </Link>
        <Button variant="quiet" onClick={onAgain}>
          Import another file
        </Button>
      </div>
    </div>
  );
}

export default function ImportEmployeesPage() {
  const fileId = useId();
  const upload = useImportEmployees();
  const [file, setFile] = useState<File | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  const onSubmit = (event: SyntheticEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!file) {
      setProblem("Choose a CSV file first.");
      return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setProblem("The file must be a .csv file.");
      return;
    }
    if (file.size > MAX_IMPORT_BYTES) {
      setProblem("The file is larger than 2 MB. Split it into smaller files.");
      return;
    }
    setProblem(null);
    upload.mutate(file);
  };

  return (
    <div className="max-w-[720px]">
      <Link
        to="/app/employees"
        className="font-mono text-xs text-ink-muted no-underline hover:text-ink"
      >
        ← Employees
      </Link>
      <h1 className="mt-4 font-serif text-[2.4rem] leading-[1.08] font-medium tracking-[-0.02em]">
        Import employees
      </h1>

      {upload.data ? (
        <Result
          result={upload.data}
          onAgain={() => {
            upload.reset();
            setFile(null);
          }}
        />
      ) : (
        <>
          <p className="mt-3 text-ink-muted">
            Add your whole company from a spreadsheet saved as CSV. People already in PolicyPilot
            are skipped, so it's safe to upload the same file again.
          </p>

          <div className="mt-8 grid gap-4 rounded-sm border border-rule bg-sheet p-5 text-sm">
            <p>
              <span className="font-medium">Required columns: </span>
              {REQUIRED.map((c, i) => (
                <span key={c}>
                  {i > 0 && ", "}
                  <code className="font-mono text-[12.5px]">{c}</code>
                </span>
              ))}
            </p>
            <p className="text-ink-muted">
              <span className="font-medium text-ink">Optional: </span>
              {OPTIONAL.map((c, i) => (
                <span key={c}>
                  {i > 0 && ", "}
                  <code className="font-mono text-[12.5px]">{c}</code>
                </span>
              ))}
            </p>
            <p className="text-ink-muted">
              Country can be a name (India, United Kingdom) or a two-letter code. UTF-8, up to 2 MB.
            </p>
          </div>

          <form onSubmit={onSubmit} className="mt-8 grid gap-5">
            <div className="grid gap-1.5">
              <label htmlFor={fileId} className="text-sm font-medium">
                CSV file
              </label>
              <input
                id={fileId}
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setFile(e.target.files?.[0] ?? null);
                  setProblem(null);
                }}
                className="block w-full cursor-pointer rounded-sm border border-dashed border-rule-strong bg-sheet p-4 text-sm file:mr-4 file:cursor-pointer file:rounded-xs file:border file:border-rule-strong file:bg-paper file:px-3 file:py-1.5 file:text-sm file:text-ink"
              />
            </div>
            {problem && <FormAlert>{problem}</FormAlert>}
            {upload.isError && <FormAlert error={upload.error} />}
            <div className="flex flex-wrap gap-3">
              <Button type="submit" disabled={upload.isPending}>
                {upload.isPending ? "Importing…" : "Import"}
              </Button>
              <Link to="/app/employees" className={buttonClasses("quiet")}>
                Cancel
              </Link>
            </div>
          </form>
        </>
      )}
    </div>
  );
}
