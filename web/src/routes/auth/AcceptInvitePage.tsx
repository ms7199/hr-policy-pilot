import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router";

import { ApiError } from "@/api/errors";
import { useAcceptInvite } from "@/auth/hooks";
import { PASSWORD_MIN, setPasswordSchema } from "@/auth/schemas";
import type { SetPasswordValues } from "@/auth/schemas";
import { applyServerErrors } from "@/components/form/applyServerErrors";
import { PasswordField } from "@/components/form/Field";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";

import { AuthLayout } from "./AuthLayout";

// Mirrors AcceptInviteRequest.token (20–200 characters) in app/schemas/auth.py.
const TOKEN_MIN = 20;
const TOKEN_MAX = 200;

export default function AcceptInvitePage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const tokenLooksValid = token.length >= TOKEN_MIN && token.length <= TOKEN_MAX;
  const accept = useAcceptInvite();
  const navigate = useNavigate();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<SetPasswordValues>({ resolver: zodResolver(setPasswordSchema) });

  const onSubmit = handleSubmit((values) => {
    accept.mutate(
      { token, password: values.password },
      {
        onSuccess: () => {
          void navigate("/app", { replace: true });
        },
        onError: (error) => {
          applyServerErrors(error, setError, ["password"]);
        },
      },
    );
  });

  const deadLink = accept.error instanceof ApiError && accept.error.code === "invalid_invite";

  return (
    <AuthLayout
      kicker="You're invited"
      title="Welcome to PolicyPilot."
      lede="Your HR team has invited you. Choose a password to finish setting up your account."
      footer={
        <p>
          Already set up?{" "}
          <Link to="/login" className="font-medium text-ledger underline underline-offset-4">
            Log in
          </Link>
        </p>
      }
    >
      {!tokenLooksValid ? (
        <FormAlert>
          This link is incomplete. Open the link from your invite email again, or ask HR for a new
          one.
        </FormAlert>
      ) : deadLink ? (
        <FormAlert error={accept.error} />
      ) : (
        <form noValidate onSubmit={(e) => void onSubmit(e)} className="grid gap-5">
          <PasswordField
            label="Choose a password"
            hint={`At least ${PASSWORD_MIN} characters.`}
            autoComplete="new-password"
            error={errors.password?.message}
            {...register("password")}
          />
          <PasswordField
            label="Repeat password"
            autoComplete="new-password"
            error={errors.confirm?.message}
            {...register("confirm")}
          />
          {accept.isError && <FormAlert error={accept.error} />}
          <Button type="submit" disabled={accept.isPending} className="mt-1 w-full justify-center">
            {accept.isPending ? "Setting up…" : "Set password and continue"}
          </Button>
        </form>
      )}
    </AuthLayout>
  );
}
