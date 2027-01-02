"use client";

import { useActionState } from "react";

import { deleteProject, type ProjectState } from "@/app/actions/projects";

export function DeleteProject({ id }: { id: number }) {
  const [state, action, pending] = useActionState<ProjectState>(
    () => deleteProject(id),
    {},
  );

  return (
    <form action={action} className="space-y-3">
      <label className="flex gap-2">
        <input type="checkbox" required />
            Delete this project, its deployments, containers and database data.
      </label>
      {state.error && (
        <p role="alert" className="text-danger">
          {state.error}
        </p>
      )}
      <button
        className="rounded-md border border-danger px-4 py-2 text-danger disabled:opacity-60"
        disabled={pending}
      >
        {pending ? "Deleting…" : "Delete project"}
      </button>
    </form>
  );
}