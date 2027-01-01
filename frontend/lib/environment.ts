import "server-only";

import { apiAsUser } from "./session";

export type Variable = { id: number; key: string };

export async function listVariables(projectId: number): Promise<Variable[]> {
  const response = await apiAsUser(`/projects/${projectId}/env`);

  if (!response.ok) throw new Error("Could not load environment variables.");

  return response.json();
}