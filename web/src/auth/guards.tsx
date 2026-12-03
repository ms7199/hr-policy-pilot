import { Navigate, Outlet, useLocation } from "react-router";

import { getLastEndReason, useSession } from "./session";

export interface AuthRedirectState {
  /** Where to go after logging in. */
  from?: string;
  /** Why the user was sent to the login page. */
  reason?: "expired" | "logout" | null;
}

/** Pages under this need a login. Without one you go to /login, then come back here. */
export function RequireAuth() {
  const session = useSession();
  const location = useLocation();
  if (!session) {
    const state: AuthRedirectState = {
      from: location.pathname + location.search,
      reason: getLastEndReason(),
    };
    return <Navigate to="/login" replace state={state} />;
  }
  return <Outlet />;
}

/** Login and signup: once you have a session, carry on to where you were going. */
export function GuestOnly() {
  const session = useSession();
  const location = useLocation();
  if (session) {
    const from = (location.state as AuthRedirectState | null)?.from;
    return <Navigate to={from?.startsWith("/app") ? from : "/app"} replace />;
  }
  return <Outlet />;
}
