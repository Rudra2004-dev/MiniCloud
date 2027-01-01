import Link from "next/link";

import { DeleteVariable } from "@/components/delete-variable";
import { EnvForm } from "@/components/env-form";
import { listVariables } from "@/lib/environment";
import { getProject } from "@/lib/projects";

export default async function EnvironmentPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const project = await getProject(id);
  const variables = await listVariables(project.id);

  return (
    <div className="max-w-md space-y-8">
      <section>
        <Link href={`/projects/${project.id}`} className="text-brand underline">
          Back to {project.name}
        </Link>
        <h1 className="mt-3 text-2xl font-semibold">Environment variables</h1>
        <p className="mt-2 text-muted">
          Changes apply on the next deployment. To replace a value, save the same
          name again.
        </p>
      </section>

      {variables.length === 0 ? (
        <p className="text-muted">No variables yet. Add one below.</p>
      ) : (
        <ul className="divide-y divide-line rounded-md border border-line bg-white">
          {variables.map((variable) => (
            <li
              key={variable.id}
              className="flex items-center justify-between gap-3 px-4 py-3"
            >
              <span className="break-all">
                <span className="font-mono">{variable.key}</span>
                <span className="ml-3 text-muted">••••••••</span>
              </span>
              <DeleteVariable projectId={project.id} id={variable.id} />
            </li>
          ))}
        </ul>
      )}

      <EnvForm projectId={project.id} />
    </div>
  );
}