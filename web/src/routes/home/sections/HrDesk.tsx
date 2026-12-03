import { Part } from "@/components/layout/Part";
import { cn } from "@/lib/cn";

import { REGISTER } from "../content";

const POINTS = [
  { title: "PDF, Word and scans", body: "Even scanned paper policies can be read." },
  { title: "Versions, not copies", body: "Uploading a new version retires the old one at once." },
  { title: "Invite your people", body: "One by one, or the whole company from a spreadsheet." },
  { title: "See what's in force", body: "Every document shows whether it's active or retired." },
] as const;

const activeCount = REGISTER.filter((row) => row.status === "active").length;

export function HrDesk() {
  return (
    <Part
      id="hr"
      no="8"
      label="For HR"
      title="Every policy in one place. Upload once, update when it changes."
      lede="This is Zentrova's policy register: each document, its version, and whether it's the one in force."
    >
      <div className="grid gap-10 lg:grid-cols-[3fr_8fr] lg:gap-16">
        <ul className="self-start text-[15px]">
          {POINTS.map((p) => (
            <li key={p.title} className="border-b border-rule py-3 first:border-t">
              <b className="block font-medium">{p.title}</b>
              <span className="text-ink-muted">{p.body}</span>
            </li>
          ))}
        </ul>

        <div className="overflow-hidden rounded-sm border border-rule-strong bg-sheet">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-rule px-4 py-3">
            <span className="font-serif text-[15px] font-medium">Policy register · Zentrova</span>
            <span className="font-mono text-xs text-ink-muted">
              {REGISTER.length} documents · {activeCount} in force
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] border-collapse text-sm">
              <caption className="sr-only">
                Zentrova policy documents with version, format and status
              </caption>
              <thead>
                <tr className="border-b border-rule text-left font-mono text-[11px] uppercase tracking-[0.06em] text-ink-muted">
                  <th scope="col" className="px-4 py-3 font-medium">
                    Code
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Document
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Version
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Format
                  </th>
                  <th scope="col" className="px-4 py-3 font-medium">
                    Status
                  </th>
                </tr>
              </thead>
              <tbody>
                {REGISTER.map((row) => {
                  const old = row.status === "superseded";
                  return (
                    <tr
                      key={`${row.code}-${row.version}`}
                      className={cn(
                        "border-b border-rule last:border-b-0",
                        old && "text-ink-muted",
                      )}
                    >
                      <td className="px-4 py-3 font-mono text-[12.5px] whitespace-nowrap">
                        {row.code}
                      </td>
                      <td
                        className={cn(
                          "px-4 py-3 font-serif text-[15px]",
                          old && "line-through decoration-redline",
                        )}
                      >
                        {row.title}
                      </td>
                      <td
                        className={cn(
                          "px-4 py-3 font-mono text-[12.5px]",
                          old && "line-through decoration-redline",
                        )}
                      >
                        {row.version}
                      </td>
                      <td className="px-4 py-3 text-[13px] text-ink-muted">{row.format}</td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <span
                          className={cn(
                            "inline-flex items-center gap-1.5 text-[13.5px]",
                            old ? "text-redline" : "text-ok",
                          )}
                        >
                          <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
                          {old ? "Retired" : "In force"}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Part>
  );
}
