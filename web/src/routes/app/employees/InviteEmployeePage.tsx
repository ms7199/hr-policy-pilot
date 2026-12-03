import { zodResolver } from "@hookform/resolvers/zod";
import { useForm, useWatch } from "react-hook-form";
import { Link } from "react-router";

import { ApiError } from "@/api/errors";
import { COUNTRY_OPTIONS } from "@/auth/schemas";
import { CopyField } from "@/components/CopyField";
import { applyServerErrors } from "@/components/form/applyServerErrors";
import { SelectField, TextField } from "@/components/form/Field";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";
import { buttonClasses } from "@/components/ui/buttonStyles";
import { useInviteEmployee } from "@/employees/api";
import { INVITE_DEFAULTS, inviteSchema } from "@/employees/schemas";
import type { InviteInput, InviteValues } from "@/employees/schemas";
import { compact } from "@/lib/compact";
import { formatDateTime } from "@/lib/format";

const ROLE_CHOICES = [
  { value: "employee", label: "Employee: asks questions" },
  { value: "hr_admin", label: "HR admin: manages policies and people" },
] as const;

export default function InviteEmployeePage() {
  const invite = useInviteEmployee();
  const {
    register,
    handleSubmit,
    setError,
    reset,
    control,
    formState: { errors },
  } = useForm<InviteInput, unknown, InviteValues>({
    resolver: zodResolver(inviteSchema),
    defaultValues: INVITE_DEFAULTS,
  });
  const country = useWatch({ control, name: "country" });

  const onSubmit = handleSubmit((values) => {
    const { other_country, country: choice, ...rest } = values;
    invite.mutate(
      {
        ...compact(rest),
        full_name: rest.full_name,
        email: rest.email,
        role: rest.role,
        country: choice === "OTHER" ? other_country.toUpperCase() : choice,
      },
      {
        onError: (error) => {
          if (error instanceof ApiError && error.code === "conflict") {
            setError("email", { type: "server", message: error.message });
            return;
          }
          applyServerErrors(error, setError, [
            "full_name",
            "email",
            "emp_code",
            "office",
            "department",
            "designation",
            "date_of_joining",
          ]);
        },
      },
    );
  });

  const result = invite.data;
  const conflict = invite.error instanceof ApiError && invite.error.code === "conflict";

  return (
    <div className="max-w-[640px]">
      <Link
        to="/app/employees"
        className="font-mono text-xs text-ink-muted no-underline hover:text-ink"
      >
        ← Employees
      </Link>
      <h1 className="mt-4 font-serif text-[2.4rem] leading-[1.08] font-medium tracking-[-0.02em]">
        {result ? `${result.employee.full_name} is invited.` : "Invite an employee"}
      </h1>

      {result ? (
        <div className="mt-6 grid gap-6">
          <p className="text-ink-muted">
            Send them this link. They'll choose a password and can start asking questions. The link
            is shown only once and works until {formatDateTime(result.invite.expires_at)}.
          </p>
          <CopyField label="Invite link" value={result.invite.invite_url} />
          <div className="flex flex-wrap gap-3">
            <Button
              onClick={() => {
                invite.reset();
                reset(INVITE_DEFAULTS);
              }}
            >
              Invite someone else
            </Button>
            <Link to={`/app/employees/${result.employee.id}`} className={buttonClasses("quiet")}>
              View {result.employee.full_name.split(" ")[0]}
            </Link>
            <Link to="/app/employees" className={buttonClasses("quiet")}>
              Back to employees
            </Link>
          </div>
        </div>
      ) : (
        <>
          <p className="mt-3 text-ink-muted">
            You'll get a link to send them. Their country decides which policy rules they see.
          </p>
          <form noValidate onSubmit={(e) => void onSubmit(e)} className="mt-8 grid gap-5">
            <TextField
              label="Full name"
              autoComplete="off"
              error={errors.full_name?.message}
              {...register("full_name")}
            />
            <TextField
              label="Work email"
              type="email"
              autoComplete="off"
              error={errors.email?.message}
              {...register("email")}
            />
            <div className="grid gap-5 sm:grid-cols-2">
              <SelectField
                label="Office country"
                options={COUNTRY_OPTIONS}
                error={errors.country?.message}
                {...register("country")}
              />
              {country === "OTHER" && (
                <TextField
                  label="Country code"
                  hint="Two letters, for example SG."
                  maxLength={2}
                  error={errors.other_country?.message}
                  {...register("other_country")}
                />
              )}
            </div>
            <SelectField label="Access" options={ROLE_CHOICES} {...register("role")} />

            <details className="group rounded-sm border border-rule">
              <summary className="cursor-pointer px-4 py-3 text-sm font-medium">
                More details <span className="font-normal text-ink-muted">(optional)</span>
              </summary>
              <div className="grid gap-5 border-t border-rule p-4 sm:grid-cols-2">
                <TextField
                  label="Employee code"
                  error={errors.emp_code?.message}
                  {...register("emp_code")}
                />
                <TextField
                  label="Date of joining"
                  type="date"
                  error={errors.date_of_joining?.message}
                  {...register("date_of_joining")}
                />
                <TextField label="Office" error={errors.office?.message} {...register("office")} />
                <TextField
                  label="Department"
                  error={errors.department?.message}
                  {...register("department")}
                />
                <TextField
                  label="Designation"
                  className="sm:col-span-2"
                  error={errors.designation?.message}
                  {...register("designation")}
                />
              </div>
            </details>

            {invite.isError && !conflict && <FormAlert error={invite.error} />}
            <div className="flex flex-wrap gap-3">
              <Button type="submit" disabled={invite.isPending}>
                {invite.isPending ? "Inviting…" : "Invite and get link"}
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
