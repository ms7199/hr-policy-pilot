import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router";

import { api, call, callVoid } from "@/api/client";
import type { components } from "@/api/schema";

import { endSession, startSession, useSession } from "./session";

export type Me = components["schemas"]["MeResponse"];
export type Role = Me["role"];
type Token = components["schemas"]["TokenResponse"];
type SignupBody = components["schemas"]["SignupRequest"];
type DemoRole = components["schemas"]["DemoLoginRequest"]["role"];

const ME_KEY = ["auth", "me"] as const;

/** The logged-in user's profile. Only runs while there is a session. */
export function useMe() {
  const session = useSession();
  return useQuery({
    queryKey: [...ME_KEY, session?.token ?? null],
    queryFn: () => call(api.GET("/api/v1/auth/me")),
    enabled: session !== null,
    staleTime: 5 * 60_000,
    retry: false,
  });
}

function begin(token: Token, demo = false): void {
  startSession(token.access_token, token.expires_in, demo);
}

export function useLogin() {
  return useMutation({
    mutationFn: (body: { email: string; password: string }) =>
      call(api.POST("/api/v1/auth/login", { body })),
    onSuccess: (token) => {
      begin(token);
    },
  });
}

export function useSignup() {
  return useMutation({
    mutationFn: (body: SignupBody) => call(api.POST("/api/v1/auth/signup", { body })),
    onSuccess: (token) => {
      begin(token);
    },
  });
}

export function useAcceptInvite() {
  return useMutation({
    mutationFn: (body: { token: string; password: string }) =>
      call(api.POST("/api/v1/auth/accept-invite", { body })),
    onSuccess: (token) => {
      begin(token);
    },
  });
}

export function useDemoLogin() {
  return useMutation({
    mutationFn: (role: DemoRole) => call(api.POST("/api/v1/auth/demo-login", { body: { role } })),
    onSuccess: (token) => {
      begin(token, true);
    },
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (body: { current_password: string; new_password: string }) =>
      callVoid(api.POST("/api/v1/auth/change-password", { body })),
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  // Leave the app first: ending the session while still on /app would make the route
  // guard send you to the login page instead of home.
  return async () => {
    await navigate("/", { replace: true });
    endSession("logout");
    queryClient.clear();
  };
}

export const ROLE_LABEL: Record<Role, string> = {
  hr_admin: "HR admin",
  employee: "Employee",
};
