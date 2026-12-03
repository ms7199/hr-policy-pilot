import { ROLE_LABEL } from "@/auth/hooks";
import type { Me } from "@/auth/hooks";
import { countryName } from "@/auth/schemas";

/** The account's facts as a ruled list. Empty optional fields are left out. */
export function AccountDetails({ me }: { me: Me }) {
  const rows: [string, string | null][] = [
    ["Name", me.full_name],
    ["Email", me.email],
    ["Company", me.company.name],
    ["Role", ROLE_LABEL[me.role]],
    ["Country", countryName(me.country)],
    ["Office", me.office],
    ["Department", me.department],
    ["Designation", me.designation],
  ];
  return (
    <dl className="border-t border-ink">
      {rows
        .filter((row): row is [string, string] => Boolean(row[1]))
        .map(([label, value]) => (
          <div
            key={label}
            className="grid grid-cols-[8rem_1fr] gap-4 border-b border-rule py-3 text-[15px]"
          >
            <dt className="text-ink-muted">{label}</dt>
            <dd className="min-w-0 break-words">{value}</dd>
          </div>
        ))}
    </dl>
  );
}
