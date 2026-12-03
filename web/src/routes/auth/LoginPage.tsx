import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useLocation } from "react-router";

import type { AuthRedirectState } from "@/auth/guards";
import { useLogin } from "@/auth/hooks";
import { loginSchema } from "@/auth/schemas";
import type { LoginValues } from "@/auth/schemas";
import { applyServerErrors } from "@/components/form/applyServerErrors";
import { PasswordField, TextField } from "@/components/form/Field";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";
import { env } from "@/env";

import { AuthLayout } from "./AuthLayout";
import { DemoLogin } from "./DemoLogin";

export default function LoginPage() {
  const location = useLocation();
  const reason = (location.state as AuthRedirectState | null)?.reason;
  const login = useLogin();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  // On success the session starts and GuestOnly moves on to the app.
  const onSubmit = handleSubmit((values) => {
    login.mutate(values, {
      onError: (error) => {
        applyServerErrors(error, setError, ["email", "password"]);
      },
    });
  });

  return (
    <AuthLayout
      kicker="Welcome back"
      title="Log in"
      lede="Use your work email and password."
      footer={
        <>
          <p>
            New to PolicyPilot?{" "}
            <Link to="/signup" className="font-medium text-ledger underline underline-offset-4">
              Set up your company
            </Link>
          </p>
          <p className="mt-2">
            Forgot your password? Ask your HR team to send you a new invite link.
          </p>
        </>
      }
    >
      <form noValidate onSubmit={(e) => void onSubmit(e)} className="grid gap-5">
        {reason === "expired" && (
          <FormAlert tone="info">Your session ended. Please log in again.</FormAlert>
        )}
        <TextField
          label="Work email"
          type="email"
          autoComplete="username"
          error={errors.email?.message}
          {...register("email")}
        />
        <PasswordField
          label="Password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register("password")}
        />
        {login.isError && <FormAlert error={login.error} />}
        <Button type="submit" disabled={login.isPending} className="mt-1 w-full justify-center">
          {login.isPending ? "Logging in…" : "Log in"}
        </Button>
      </form>

      {env.VITE_DEMO_LOGIN && (
        <section aria-labelledby="demo-title" className="mt-10">
          <h2
            id="demo-title"
            className="mb-3 flex items-center gap-3 font-mono text-[11.5px] uppercase tracking-[0.06em] text-ink-muted"
          >
            Or open the demo company
            <span aria-hidden="true" className="h-px flex-1 bg-rule" />
          </h2>
          <DemoLogin />
        </section>
      )}
    </AuthLayout>
  );
}
