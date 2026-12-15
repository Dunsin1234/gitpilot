import { publicOnly } from "./build";
import { createContext, useSyncExternalStore } from "react";
import { QueryClient } from "@tanstack/react-query";

export const OwnerAccess = createContext(() => {});

type Mode = "demo" | "owner" | "expired" | "unavailable";
const listeners = new Set<() => void>();
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
function workspace(mode: Mode) {
  return {
    mode,
    client: new QueryClient({
      defaultOptions: { queries: { retry: 1, staleTime: 1500 } },
    }),
  };
}
let current = workspace("demo");
let credentials: { token: string; controller: AbortController } | undefined;
export function useSession() {
  return useSyncExternalStore(subscribe, () => current);
}
function switchMode(mode: Mode, token?: string) {
  const previous = credentials;
  const oldClient = current.client;
  credentials = token
    ? { token, controller: new AbortController() }
    : undefined;
  current = workspace(mode);
  previous?.controller.abort();
  oldClient.clear();
  listeners.forEach((notify) => notify());
}
export function signOut() {
  switchMode("demo");
}
const base = import.meta.env.VITE_API_BASE || "/backend";
async function send(
  path: string,
  token: string,
  signal: AbortSignal,
  body?: object,
) {
  try {
    return await fetch(base + path, {
      signal,
      cache: "no-store",
      redirect: "error",
      credentials: "omit",
      headers: {
        Authorization: "Bearer " + token,
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      ...(body ? { method: "POST", body: JSON.stringify(body) } : {}),
    });
  } catch {
    if (signal.aborted) throw signal.reason;
    throw new Error("Network error. Check your connection to the API.");
  }
}
export async function signIn(token: string, cancel: AbortSignal) {
  if (publicOnly) throw new Error("Read-only demonstration.");
  const signal = AbortSignal.any([cancel, AbortSignal.timeout(12000)]);
  const response = await send("/api/v1/auth/me", token, signal);
  if (response.status === 401)
    throw new Error("Invalid access token. Check the token and try again.");
  if (response.status === 503)
    throw new Error(
      "Owner authentication is unavailable. Check the server configuration.",
    );
  const identity = await response.json().catch(() => null);
  signal.throwIfAborted();
  if (!response.ok || identity?.role !== "owner")
    throw new Error("The server could not verify owner access.");
  switchMode("owner", token);
}
export async function ownerRequest(
  path: string,
  signal: AbortSignal,
  body?: object,
) {
  if (publicOnly) throw new Error("Read-only demonstration.");
  const session = credentials;
  if (!session) throw new Error("Owner access required.");
  const active = AbortSignal.any([signal, session.controller.signal]);
  const response = await send(path, session.token, active, body);
  active.throwIfAborted();
  if (response.status === 401) {
    switchMode("expired");
    throw new Error("Session expired.");
  }
  const json = await response.json().catch((error) => {
    if (error instanceof SyntaxError) return null;
    throw new Error("Network error. The response was interrupted.");
  });
  active.throwIfAborted();
  if (
    response.status === 503 &&
    json?.detail === "Authentication is not configured"
  ) {
    switchMode("unavailable");
    throw new Error("Authentication unavailable.");
  }
  return { response, json };
}
