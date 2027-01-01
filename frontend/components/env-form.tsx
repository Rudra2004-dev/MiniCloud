"use client";

import { useActionState } from "react";

import { setVariable } from "@/app/actions/environment";

const inputClass =
  "mt-1 w-full rounded-md border border-line bg-white px-3 py-2 " +
  "focus:outline-2 focus:outline-brand";

export function EnvForm({ projectId }: { projectId: number }) {
  const [state, action, pending] = useActionState(
    setVariable.bind(null, projectId),
    {},
  );

  return (
    <form action={action} className="space-y-3">
      <label className="block">
        Name
        <input
          className={inputClass}
          name="key"
          placeholder="DATABASE_URL"
          pattern="[A-Za-z_][A-Za-z0-9_]*"
          maxLength={128}
          autoComplete="off"
          required
        />
      </label>
      <label className="block">
        Value
        <input
          className={inputClass}
          name="value"
          type="password"
          maxLength={4096}
          autoComplete="new-password"
        />
      </label>
      {state.error && (
        <p role="alert" className="text-danger">
          {state.error}
        </p>
      )}
      {state.saved && <p role="status">Saved. Redeploy to apply it.</p>}
      <button
        className="rounded-md bg-brand px-4 py-2 font-medium text-white disabled:opacity-60"
        disabled={pending}
      >
        {pending ? "Saving…" : "Save variable"}
      </button>
    </form>
  );
}