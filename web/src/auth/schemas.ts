import { z } from "zod";

/*
 * Form rules. They mirror app/schemas/auth.py so mistakes show up before a request is
 * sent; the server still validates everything.
 */

export const PASSWORD_MIN = 10;
const PASSWORD_MAX = 128;
const NAME_MAX = 200;

const email = z.email("Enter a valid email address.");

const newPassword = z
  .string()
  .min(PASSWORD_MIN, `Use at least ${PASSWORD_MIN} characters.`)
  .max(PASSWORD_MAX, `Use at most ${PASSWORD_MAX} characters.`);

const name = (what: string) =>
  z.string().trim().min(1, `Enter ${what}.`).max(NAME_MAX, `Keep it under ${NAME_MAX} characters.`);

export const loginSchema = z.object({
  email,
  password: z.string().min(1, "Enter your password."),
});
export type LoginValues = z.infer<typeof loginSchema>;

/** Offices the product is built for, plus "other" for any two-letter country code. */
export const COUNTRY_OPTIONS = [
  { value: "IN", label: "India" },
  { value: "GB", label: "United Kingdom" },
  { value: "AE", label: "United Arab Emirates" },
  { value: "OTHER", label: "Another country" },
] as const;

export const signupSchema = z
  .object({
    company_name: name("your company's name"),
    full_name: name("your name"),
    email,
    country: z.enum(["IN", "GB", "AE", "OTHER"], "Choose your office country."),
    other_country: z.string().trim(),
    password: newPassword,
    confirm: z.string(),
  })
  .refine((v) => v.country !== "OTHER" || /^[A-Za-z]{2}$/.test(v.other_country), {
    path: ["other_country"],
    message: "Enter the two-letter country code, for example SG.",
  })
  .refine((v) => v.password === v.confirm, {
    path: ["confirm"],
    message: "The passwords don't match.",
  });
export type SignupValues = z.infer<typeof signupSchema>;

export const setPasswordSchema = z
  .object({ password: newPassword, confirm: z.string() })
  .refine((v) => v.password === v.confirm, {
    path: ["confirm"],
    message: "The passwords don't match.",
  });
export type SetPasswordValues = z.infer<typeof setPasswordSchema>;

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password."),
    new_password: newPassword,
    confirm: z.string(),
  })
  .refine((v) => v.new_password === v.confirm, {
    path: ["confirm"],
    message: "The passwords don't match.",
  })
  .refine((v) => v.new_password !== v.current_password, {
    path: ["new_password"],
    message: "Choose a password different from your current one.",
  });
export type ChangePasswordValues = z.infer<typeof changePasswordSchema>;

const COUNTRY_NAMES: Record<string, string> = {
  IN: "India",
  GB: "United Kingdom",
  AE: "United Arab Emirates",
};

export function countryName(code: string): string {
  return COUNTRY_NAMES[code.toUpperCase()] ?? code.toUpperCase();
}
