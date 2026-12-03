import { z } from "zod";

// Build-time config, validated once at startup. Only VITE_* variables reach the browser.
const EnvSchema = z.object({
  VITE_API_BASE_URL: z.url(),
  // Shows the "Try the demo" buttons. Only for environments where the API has
  // DEMO_LOGIN_ENABLED on (local dev); off by default.
  VITE_DEMO_LOGIN: z
    .enum(["true", "false"])
    .default("false")
    .transform((value) => value === "true"),
});

export type Env = z.infer<typeof EnvSchema>;

export function parseEnv(source: Record<string, unknown>): Env {
  const result = EnvSchema.safeParse(source);
  if (!result.success) {
    throw new Error(`Invalid web app config:\n${z.prettifyError(result.error)}`);
  }
  return result.data;
}

export const env = parseEnv(import.meta.env);
