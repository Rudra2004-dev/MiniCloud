import Link from "next/link";

import { AutoRefresh } from "@/components/auto-refresh";
import { DeploymentActions } from "@/components/deployment-actions";
import { LogViewer } from "@/components/log-viewer";
import { StatusBadge } from "@/components/status-badge";
import { getDeployment, isActive } from "@/lib/deployments";
import { getProject } from "@/lib/projects";

export default async function DeploymentPage({
  params,
}: {
  params: Promise<{ id: string; depId: string }>;
}) {
  const { id, depId } = await params;
  const project = await getProject(id);
  const deployment = await getDeployment(project.id, depId);

  return (
    <div className="space-y-4">
      <AutoRefresh active={isActive(deployment)} />

      <Link href={`/projects/${project.id}`} className="text-brand underline">
        Back to {project.name}
      </Link>
      <div className="flex items-center gap-3">
        <h1 className="text-2xl font-semibold">Deployment {deployment.id}</h1>
        <StatusBadge status={deployment.status} />
      </div>
      <p className="break-all text-muted">
        {deployment.repository_url} ({deployment.branch})
      </p>
      {deployment.url && (
        <a
          href={deployment.url}
          target="_blank"
          rel="noreferrer"
          className="block text-brand underline"
        >
          {deployment.url}
        </a>
      )}
      {deployment.error_message && (
        <pre className="overflow-x-auto rounded-md border border-line bg-white p-4 whitespace-pre-wrap">
          {deployment.error_message}
        </pre>
      )}
      <DeploymentActions
        projectId={project.id}
        id={deployment.id}
        running={deployment.status === "running"}
      />
      {deployment.status === "running" && (
        <LogViewer projectId={project.id} id={deployment.id} />
      )}
    </div>
  );
}