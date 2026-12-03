import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { ApiError } from "@/api/errors";
import { useChangePassword } from "@/auth/hooks";
import { changePasswordSchema, PASSWORD_MIN } from "@/auth/schemas";
import type { ChangePasswordValues } from "@/auth/schemas";
import { useSession } from "@/auth/session";
import { applyServerErrors } from "@/components/form/applyServerErrors";
import { PasswordField } from "@/components/form/Field";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";

import { AccountDetails } from "./AccountDetails";
import { useAccount } from "./useAccount";

function ChangePasswordForm() {
  const change = useChangePassword();
  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { errors },
  } = useForm<ChangePasswordValues>({ resolver: zodResolver(changePasswordSchema) });

  const onSubmit = handleSubmit((values) => {
    change.mutate(
      { current_password: values.current_password, new_password: values.new_password },
      {
        onSuccess: () => {
          reset();
          toast.success("Password changed.");
        },
        onError: (error) => {
          if (error instanceof ApiError && error.status === 401) {
            setError("current_password", { type: "server", message: error.message });
            return;
          }
          applyServerErrors(error, setError, ["current_password", "new_password"]);
        },
      },
    );
  });

  const showAlert =
    change.isError && !(change.error instanceof ApiError && change.error.status === 401);

  return (
    <form noValidate onSubmit={(e) => void onSubmit(e)} className="grid max-w-[420px] gap-5">
      <PasswordField
        label="Current password"
        autoComplete="current-password"
        error={errors.current_password?.message}
        {...register("current_password")}
      />
      <PasswordField
        label="New password"
        hint={`At least ${PASSWORD_MIN} characters.`}
        autoComplete="new-password"
        error={errors.new_password?.message}
        {...register("new_password")}
      />
      <PasswordField
        label="Repeat new password"
        autoComplete="new-password"
        error={errors.confirm?.message}
        {...register("confirm")}
      />
      {showAlert && <FormAlert error={change.error} />}
      <Button type="submit" disabled={change.isPending} className="justify-self-start">
        {change.isPending ? "Saving…" : "Change password"}
      </Button>
    </form>
  );
}

export default function ProfilePage() {
  const me = useAccount();
  const session = useSession();

  return (
    <div className="grid gap-14 lg:grid-cols-2 lg:gap-20">
      <section aria-labelledby="profile-title">
        <p className="font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted">Profile</p>
        <h1
          id="profile-title"
          className="mt-3 mb-8 font-serif text-[2.4rem] leading-[1.08] font-medium tracking-[-0.02em]"
        >
          Your account
        </h1>
        <AccountDetails me={me} />
        <p className="mt-4 text-sm text-ink-muted">
          Something wrong here? Your HR team can update your details.
        </p>
      </section>

      <section aria-labelledby="password-title">
        <h2
          id="password-title"
          className="mb-6 font-serif text-2xl font-medium tracking-[-0.01em] lg:mt-[4.6rem]"
        >
          Change password
        </h2>
        {session?.demo ? (
          <FormAlert tone="info">
            Password changes are turned off for demo accounts, so the demo keeps working for
            everyone.
          </FormAlert>
        ) : (
          <ChangePasswordForm />
        )}
      </section>
    </div>
  );
}
