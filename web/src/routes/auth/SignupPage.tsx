import { zodResolver } from "@hookform/resolvers/zod";
import { useForm, useWatch } from "react-hook-form";
import { Link } from "react-router";

import { ApiError } from "@/api/errors";
import { useSignup } from "@/auth/hooks";
import { COUNTRY_OPTIONS, PASSWORD_MIN, signupSchema } from "@/auth/schemas";
import type { SignupValues } from "@/auth/schemas";
import { applyServerErrors } from "@/components/form/applyServerErrors";
import { PasswordField, SelectField, TextField } from "@/components/form/Field";
import { FormAlert } from "@/components/form/FormAlert";
import { Button } from "@/components/ui/Button";

import { AuthLayout } from "./AuthLayout";

export default function SignupPage() {
  const signup = useSignup();
  const {
    register,
    handleSubmit,
    setError,
    control,
    formState: { errors },
  } = useForm<SignupValues>({
    resolver: zodResolver(signupSchema),
    defaultValues: { country: "IN", other_country: "" },
  });
  const country = useWatch({ control, name: "country" });

  // On success the session starts and GuestOnly moves on to the app.
  const onSubmit = handleSubmit((values) => {
    const body = {
      company_name: values.company_name,
      full_name: values.full_name,
      email: values.email,
      password: values.password,
      country: values.country === "OTHER" ? values.other_country.toUpperCase() : values.country,
    };
    signup.mutate(body, {
      onError: (error) => {
        if (error instanceof ApiError && error.code === "conflict") {
          setError("email", { type: "server", message: error.message });
          return;
        }
        applyServerErrors(error, setError, ["company_name", "full_name", "email", "password"]);
      },
    });
  });

  const conflict = signup.error instanceof ApiError && signup.error.code === "conflict";

  return (
    <AuthLayout
      kicker="Set up PolicyPilot"
      title="Create your company's space."
      lede="You'll be its first HR admin. Upload your policies and invite your people afterwards."
      footer={
        <p>
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-ledger underline underline-offset-4">
            Log in
          </Link>
        </p>
      }
    >
      <form noValidate onSubmit={(e) => void onSubmit(e)} className="grid gap-5">
        <TextField
          label="Company name"
          autoComplete="organization"
          error={errors.company_name?.message}
          {...register("company_name")}
        />
        <TextField
          label="Your name"
          autoComplete="name"
          error={errors.full_name?.message}
          {...register("full_name")}
        />
        <TextField
          label="Work email"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register("email")}
        />
        <SelectField
          label="Your office country"
          hint="Answers follow the rules for each employee's country."
          options={COUNTRY_OPTIONS}
          error={errors.country?.message}
          {...register("country")}
        />
        {country === "OTHER" && (
          <TextField
            label="Country code"
            hint="Two letters, for example SG for Singapore."
            maxLength={2}
            autoComplete="country"
            error={errors.other_country?.message}
            {...register("other_country")}
          />
        )}
        <PasswordField
          label="Password"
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
        {signup.isError && !conflict && <FormAlert error={signup.error} />}
        <Button type="submit" disabled={signup.isPending} className="mt-1 w-full justify-center">
          {signup.isPending ? "Creating your company…" : "Create company"}
        </Button>
      </form>
    </AuthLayout>
  );
}
