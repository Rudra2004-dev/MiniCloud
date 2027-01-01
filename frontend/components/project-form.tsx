"use client";

import { useActionState } from "react";

import type { ProjectState } from "@/app/actions/projects";

const inputClass =
  "mt-1 w-full rounded-md border border-line bg-white px-3 py-2 " +
  "focus:outline-2 focus:outline-brand";

type Props = {
  action: (state: ProjectState, form: FormData) => Promise<ProjectState>;
  submitLabel: string;
  name?: string;
  description?: string | null;
};

export function ProjectForm({ action, submitLabel, name, description }: Props) {
  const [state, formAction, pending] = useActionState(action, {});

  return (
    <form action={formAction} className="space-y-3">
      <label className="block">
        Name
        <input
          className={inputClass}
          name="name"
          defaultValue={name}
          maxLength={100}
          required
        />
      </label>
      <label className="block">
        Description (optional)
        <textarea
          className={inputClass}
          name="description"
          defaultValue={description ?? ""}
          rows={2}
        />
      </label>
      {state.error && (
        <p role="alert" className="text-danger">
          {state.error}
        </p>
      )}
      {state.saved && <p role="status">Saved.</p>}
      <button
        className="rounded-md bg-brand px-4 py-2 font-medium text-white disabled:opacity-60"
        disabled={pending}
      >
        {pending ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}