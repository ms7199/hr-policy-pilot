import { z } from "zod";

/* Mirrors InviteEmployeeRequest in app/schemas/employee.py (ShortText = 1–150 characters). */

const SHORT_MAX = 150;

const optionalText = z
  .string()
  .trim()
  .max(SHORT_MAX, `Keep it under ${SHORT_MAX} characters.`)
  .transform((v) => (v === "" ? undefined : v));

export const inviteSchema = z
  .object({
    full_name: z
      .string()
      .trim()
      .min(1, "Enter their full name.")
      .max(SHORT_MAX, `Keep it under ${SHORT_MAX} characters.`),
    email: z.email("Enter a valid work email."),
    country: z.enum(["IN", "GB", "AE", "OTHER"], "Choose their office country."),
    other_country: z.string().trim(),
    role: z.enum(["employee", "hr_admin"]),
    emp_code: optionalText,
    office: optionalText,
    department: optionalText,
    designation: optionalText,
    date_of_joining: z
      .string()
      .refine((v) => v === "" || /^\d{4}-\d{2}-\d{2}$/.test(v), "Use a full date.")
      .transform((v) => (v === "" ? undefined : v)),
  })
  .refine((v) => v.country !== "OTHER" || /^[A-Za-z]{2}$/.test(v.other_country), {
    path: ["other_country"],
    message: "Enter the two-letter country code, for example SG.",
  });

export type InviteInput = z.input<typeof inviteSchema>;
export type InviteValues = z.output<typeof inviteSchema>;

export const INVITE_DEFAULTS: InviteInput = {
  full_name: "",
  email: "",
  country: "IN",
  other_country: "",
  role: "employee",
  emp_code: "",
  office: "",
  department: "",
  designation: "",
  date_of_joining: "",
};

export const MAX_IMPORT_BYTES = 2 * 1024 * 1024; // mirrors employee_service.MAX_IMPORT_BYTES
