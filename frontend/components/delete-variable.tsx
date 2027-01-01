"use client";

import { useActionState } from "react";

import { deleteVariable, type EnvState } from "@/app/actions/environment";

export function DeleteVariable({ projectId, id }: { projectId: number; id: number }) {
  const [state, action, pending] = useActionState<EnvState>(
    () => deleteVariable(projectId, id),
    {},
  );

  return (
    <form action={action} className="flex items-center gap-2">
      {state.error && (
        <span role="alert" className="text-danger">
          {state.error}
        </span>
      )}
      <button
        className="rounded-md border border-line px-3 py-1 disabled:opacity-60"
        disabled={pending}
      >
        {pending ? "Deleting…" : "Delete"}
      </button>
    </form>
  );
}