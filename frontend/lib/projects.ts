import "server-only";

import { notFound } from "next/navigation";

import { apiAsUser } from "./session";

export type Project = {
  id: number;
  name: string;
  description: string | null;
  custom_domain: string | null;
  created_at: string;
};

export async function listProjects(): Promise<Project[]> {
  const response = await apiAsUser("/projects");

  if (!response.ok) throw new Error("Could not load your projects.");

  return response.json();
}

export async function getProject(id: string): Promise<Project> {
  if (!/^\d+$/.test(id)) notFound();

  const response = await apiAsUser(`/projects/${id}`);

  if (response.status === 404) notFound();
  if (!response.ok) throw new Error("Could not load this project.");

  return response.json();
}