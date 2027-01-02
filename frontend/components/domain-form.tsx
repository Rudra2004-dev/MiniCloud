"use client";

import { useActionState, useState } from "react";

import { setDomain } from "@/app/actions/projects";

type Props = { projectId: number; domain: string | null };

export function DomainForm({ projectId, domain }: Props) {
  const [value, setValue] = useState(domain ?? "");
  const [state, action, pending] = useActionState(
    setDomain.bind(null, projectId),
    {},
  );

  return (
    <form action={action} className="space-y-3">
      <label className="block">
        Domain
        <input
          className="mt-1 w-full rounded-md border border-line bg-white px-3 py-2 focus:outline-2 focus:outline-brand"
          name="domain"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder="myapp.localhost"
          maxLength={253}
          autoComplete="off"
        />
      </label>
      <p className="text-muted">
        Leave empty to remove it. Changes apply on the next deployment.
      </p>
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
        {pending ? "Saving…" : "Save domain"}
      </button>
    </form>
  );
}