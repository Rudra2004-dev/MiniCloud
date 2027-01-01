"use client";

import Link from "next/link";
import { useActionState } from "react";

import { login, register, type AuthState } from "@/app/actions/auth";

const inputClass =
  "mt-1 w-full rounded-md border border-line bg-white px-3 py-2 " +
  "focus:outline-2 focus:outline-brand";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const isLogin = mode === "login";
  const [state, action, pending] = useActionState<AuthState, FormData>(
    isLogin ? login : register,
    {},
  );

  return (
    <main className="mx-auto max-w-sm px-6 py-24">
      <p className="text-xl font-bold text-brand">MiniCloud</p>
      <h1 className="mt-6 text-3xl font-semibold">
        {isLogin ? "Log in" : "Create your account"}
      </h1>

      <form action={action} className="mt-8 space-y-4">
        <label className="block">
          Email
          <input
            className={inputClass}
            name="email"
            type="email"
            autoComplete="email"
            defaultValue={state.email}
            required
          />
        </label>
        <label className="block">
          Password
          <input
            className={inputClass}
            name="password"
            type="password"
            autoComplete={isLogin ? "current-password" : "new-password"}
            minLength={isLogin ? undefined : 8}
            maxLength={128}
            required
          />
        </label>

        {state.error && (
          <p role="alert" className="text-danger">
            {state.error}
          </p>
        )}

        <button
          className="w-full rounded-md bg-brand px-4 py-2 font-medium text-white disabled:opacity-60"
          disabled={pending}
        >
          {pending ? "Please wait…" : isLogin ? "Log in" : "Create account"}
        </button>
      </form>

      <p className="mt-6 text-muted">
        {isLogin ? "New here? " : "Already have an account? "}
        <Link className="text-brand underline" href={isLogin ? "/register" : "/login"}>
          {isLogin ? "Create an account" : "Log in"}
        </Link>
      </p>
    </main>
  );
}