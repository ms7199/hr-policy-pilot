import { useSyncExternalStore } from "react";

/**
 * The login session (docs: web/PLAN.md §3).
 *
 * The API issues a bearer token (60 minutes, no refresh token). It lives in memory and is
 * mirrored to sessionStorage, so a page reload keeps you logged in but closing the tab
 * logs you out. When the token expires, the session ends by itself and the app sends
 * you to the login page.
 */

export interface Session {
  token: string;
  /** Epoch milliseconds. */
  expiresAt: number;
  /** Logged in through a "Try the demo" button. */
  demo: boolean;
}

export type EndReason = "expired" | "logout";

const STORAGE_KEY = "pp-session";

let current: Session | null = null;
let lastEndReason: EndReason | null = null;
let expiryTimer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();

function emit(): void {
  for (const listener of listeners) listener();
}

function isSession(value: unknown): value is Session {
  if (typeof value !== "object" || value === null) return false;
  const v = value as Record<string, unknown>;
  return (
    typeof v.token === "string" && typeof v.expiresAt === "number" && typeof v.demo === "boolean"
  );
}

function save(session: Session | null): void {
  try {
    if (session) sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    else sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    // Storage blocked: the session still works until the page is reloaded.
  }
}

function scheduleExpiry(session: Session): void {
  clearTimeout(expiryTimer);
  const remaining = session.expiresAt - Date.now();
  expiryTimer = setTimeout(
    () => {
      endSession("expired");
    },
    Math.max(0, remaining),
  );
}

/** Restore a saved session after a reload (called once at startup and by tests). */
export function restoreSession(): void {
  let saved: unknown = null;
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    saved = raw ? JSON.parse(raw) : null;
  } catch {
    saved = null;
  }
  lastEndReason = null;
  clearTimeout(expiryTimer);
  if (isSession(saved) && saved.expiresAt > Date.now()) {
    current = saved;
    scheduleExpiry(saved);
  } else {
    current = null;
    save(null);
  }
  emit();
}

export function getSession(): Session | null {
  return current;
}

export function startSession(token: string, expiresInSeconds: number, demo = false): void {
  current = { token, expiresAt: Date.now() + expiresInSeconds * 1000, demo };
  lastEndReason = null;
  save(current);
  scheduleExpiry(current);
  emit();
}

export function endSession(reason: EndReason): void {
  if (!current) return;
  current = null;
  lastEndReason = reason;
  clearTimeout(expiryTimer);
  save(null);
  emit();
}

/** Why the last session ended, if it did ("expired" shows a notice on the login page). */
export function getLastEndReason(): EndReason | null {
  return lastEndReason;
}

export function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function useSession(): Session | null {
  return useSyncExternalStore(subscribe, getSession, getSession);
}

restoreSession();
