import Link from "next/link";

import { updateProject } from "@/app/actions/projects";
import { DeleteProject } from "@/components/delete-project";
import { DomainForm } from "@/components/domain-form";
import { ProjectForm } from "@/components/project-form";
import { getProject } from "@/lib/projects";

export default async function SettingsPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const project = await getProject(id);

  return (
    <div className="max-w-md space-y-10">
      <section>
        <Link href={`/projects/${project.id}`} className="text-brand underline">
          Back to {project.name}
        </Link>
        <h1 className="mt-3 mb-4 text-2xl font-semibold">Settings</h1>
        <ProjectForm
          action={updateProject.bind(null, project.id)}
          submitLabel="Save changes"
          name={project.name}
          description={project.description}
        />
      </section>

      <section className="border-t border-line pt-6">
        <h2 className="mb-3 text-lg font-semibold">Custom domain</h2>
        <DomainForm projectId={project.id} domain={project.custom_domain} />
      </section>

      <section className="border-t border-line pt-6">
        <DeleteProject id={project.id} />
      </section>
    </div>
  );
}