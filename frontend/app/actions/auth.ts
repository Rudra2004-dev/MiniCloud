"use server";

import { redirect } from "next/navigation";

import { api } from "@/lib/api";
import { createSession, deleteSession } from "@/lib/session";

export type AuthState = { error?: string; email?: string };

const UNREACHABLE = "Can’t reach the API. Check that FastAPI is running.";

function send(path: string, body: object) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

async function signIn(email: string, password: string) {
  const response = await send("/auth/login", { email, password });

  if (!response.ok) return false;

  const data = await response.json();
  await createSession(data.access_token);
  return true;
}

export async function login(_: AuthState, form: FormData): Promise<AuthState> {
  const email = String(form.get("email"));
  const password = String(form.get("password"));

  try {
    if (!(await signIn(email, password))) {
      return { error: "Wrong email or password.", email };
    }
  } catch {
    return { error: UNREACHABLE, email };
  }

  redirect("/projects");
}

export async function register(_: AuthState, form: FormData): Promise<AuthState> {
  const email = String(form.get("email"));
  const password = String(form.get("password"));

  try {
    const response = await send("/auth/register", { email, password });

    if (response.status === 409) {
      return { error: "That email is already registered. Log in instead.", email };
    }
    if (!response.ok) {
      return {
        error: "Use a valid email and a password of 8 to 128 characters.",
        email,
      };
    }
    if (!(await signIn(email, password))) {
      return { error: "Account created. Log in to continue.", email };
    }
  } catch {
    return { error: UNREACHABLE, email };
  }

  redirect("/projects");
}

export async function logout() {
  await deleteSession();
  redirect("/login");
}