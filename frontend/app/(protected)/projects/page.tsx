import Link from "next/link";

import { createProject } from "@/app/actions/projects";
import { ProjectForm } from "@/components/project-form";
import { listProjects } from "@/lib/projects";

export default async function ProjectsPage() {
  const projects = await listProjects();

  return (
    <div className="space-y-10">
      <section>
        <h1 className="text-2xl font-semibold">Projects</h1>
        {projects.length === 0 ? (
          <p className="mt-3 text-muted">No projects yet. Create your first one below.</p>
        ) : (
          <ul className="mt-4 divide-y divide-line rounded-md border border-line bg-white">
            {projects.map((project) => (
              <li key={project.id}>
                <Link
                  href={`/projects/${project.id}`}
                  className="block px-4 py-3 hover:bg-sky"
                >
                  <span className="font-medium text-brand">{project.name}</span>
                  {project.description && (
                    <span className="block text-muted">{project.description}</span>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="max-w-md">
        <h2 className="mb-3 text-lg font-semibold">New project</h2>
        <ProjectForm action={createProject} submitLabel="Create project" />
      </section>
    </div>
  );
}