import "server-only";

import { notFound } from "next/navigation";

import { apiAsUser } from "./session";

export type Deployment = {
  id: number;
  repository_url: string;
  branch: string;
  status: string;
  url: string | null;
  error_message: string | null;
  created_at: string;
};

export function isActive(deployment: Deployment) {
  return ["queued", "pending", "processing"].includes(deployment.status);
}

export async function listDeployments(projectId: number): Promise<Deployment[]> {
  const response = await apiAsUser(`/projects/${projectId}/deployments`);

  if (!response.ok) throw new Error("Could not load deployments.");

  return response.json();
}

export async function getDeployment(
  projectId: number,
  id: string,
): Promise<Deployment> {
  if (!/^\d+$/.test(id)) notFound();

  const response = await apiAsUser(`/projects/${projectId}/deployments/${id}`);

  if (response.status === 404) notFound();
  if (!response.ok) throw new Error("Could not load this deployment.");

  return response.json();
}