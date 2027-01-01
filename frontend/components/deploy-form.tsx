"use client";

import { useActionState } from "react";

import { deploy } from "@/app/actions/deployments";

const inputClass =
  "mt-1 w-full rounded-md border border-line bg-white px-3 py-2 " +
  "focus:outline-2 focus:outline-brand";

export function DeployForm({ projectId }: { projectId: number }) {
  const [state, action, pending] = useActionState(
    deploy.bind(null, projectId),
    {},
  );

  return (
    <form action={action} className="space-y-3">
      <label className="block">
        Repository URL
        <input
          className={inputClass}
          name="repository_url"
          type="url"
          pattern="https://.*"
          placeholder="https://github.com/you/your-app"
          maxLength={2048}
          required
        />
      </label>
      <label className="block">
        Branch
        <input
          className={inputClass}
          name="branch"
          defaultValue="main"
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
        className="rounded-md bg-brand px-4 py-2 font-medium text-white disabled:opacity-60"
        disabled={pending}
      >
        {pending ? "Deploying…" : "Deploy"}
      </button>
    </form>
  );
}