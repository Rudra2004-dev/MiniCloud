"use client";

import { useActionState } from "react";

import {
  redeploy,
  stopDeployment,
  type DeployState,
} from "@/app/actions/deployments";

type Props = { projectId: number; id: number; running: boolean };

const buttonClass = "rounded-md border border-line bg-white px-3 py-1 disabled:opacity-60";

export function DeploymentActions({ projectId, id, running }: Props) {
  const [redeployState, redeployAction, redeploying] = useActionState<DeployState>(
    () => redeploy(projectId, id),
    {},
  );
  const [stopState, stopAction, stopping] = useActionState<DeployState>(
    () => stopDeployment(projectId, id),
    {},
  );
  const error = redeployState.error ?? stopState.error;

  return (
    <div className="flex flex-wrap items-center gap-2">
      <form action={redeployAction}>
        <button className={buttonClass} disabled={redeploying}>
          {redeploying ? "Redeploying…" : "Redeploy"}
        </button>
      </form>
      {running && (
        <form action={stopAction}>
          <button className={buttonClass} disabled={stopping}>
            {stopping ? "Stopping…" : "Stop"}
          </button>
        </form>
      )}
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
    </div>
  );
}