import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { api } from "./api";

const COOKIE = "minicloud_token";
// Matches ACCESS_TOKEN_EXPIRE_MINUTES in the backend.
const MAX_AGE_SECONDS = 30 * 60;

export type User = { id: number; email: string };

export async function createSession(token: string) {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: MAX_AGE_SECONDS,
    path: "/",
  });
}

export async function deleteSession() {
  (await cookies()).delete(COOKIE);
}

/** Calls the API as the signed-in user. */
export async function apiAsUser(path: string, init: RequestInit = {}) {
  const token = (await cookies()).get(COOKIE)?.value;

  if (!token) redirect("/login");

  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);

  const response = await api(path, { ...init, headers });

  if (response.status === 401) redirect("/login");

  return response;
}

/** Returns the signed-in user, or sends the visitor to the login page. */
export async function requireUser(): Promise<User> {
  const response = await apiAsUser("/auth/me");

  if (!response.ok) throw new Error("Could not load your account.");

  return response.json();
}