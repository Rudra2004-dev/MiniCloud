import Link from "next/link";

import { AutoRefresh } from "@/components/auto-refresh";
import { DeployForm } from "@/components/deploy-form";
import { DeploymentActions } from "@/components/deployment-actions";
import { StatusBadge } from "@/components/status-badge";
import { isActive, listDeployments } from "@/lib/deployments";
import { getProject } from "@/lib/projects";

export default async function ProjectPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const project = await getProject(id);
  const deployments = await listDeployments(project.id);

  return (
    <div className="space-y-10">
      <AutoRefresh active={deployments.some(isActive)} />

      <section>
        <Link href="/projects" className="text-brand underline">
          Back to projects
        </Link>
        <div className="mt-3 flex items-center justify-between gap-4">
          <h1 className="text-2xl font-semibold">{project.name}</h1>
          <nav className="flex gap-4">
            <Link href={`/projects/${project.id}/env`} className="text-brand underline">
              Variables
            </Link>
            <Link
              href={`/projects/${project.id}/settings`}
              className="text-brand underline"
            >
              Settings
            </Link>
          </nav>
        </div>
      </section>

      <section className="max-w-md">
        <h2 className="mb-3 text-lg font-semibold">New deployment</h2>
        <DeployForm projectId={project.id} />
      </section>

      <section>
        <h2 className="mb-3 text-lg font-semibold">History</h2>
        {deployments.length === 0 ? (
          <p className="text-muted">Nothing deployed yet. Add a repository above.</p>
        ) : (
          <ul className="divide-y divide-line rounded-md border border-line bg-white">
            {deployments.map((deployment) => (
              <li key={deployment.id} className="space-y-2 px-4 py-3">
                <div className="flex flex-wrap items-center gap-3">
                  <Link
                    href={`/projects/${project.id}/deployments/${deployment.id}`}
                    className="font-medium text-brand underline"
                  >
                    Deployment {deployment.id}
                  </Link>
                  <StatusBadge status={deployment.status} />
                  {deployment.url && (
                    <a
                      href={deployment.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-brand underline"
                    >
                      Open app
                    </a>
                  )}
                </div>
                <p className="break-all text-muted">
                  {deployment.repository_url} ({deployment.branch})
                </p>
                <DeploymentActions
                  projectId={project.id}
                  id={deployment.id}
                  running={deployment.status === "running"}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}