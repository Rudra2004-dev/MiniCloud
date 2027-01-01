"use server";

import { revalidatePath } from "next/cache";

import { apiAsUser } from "@/lib/session";

export type DeployState = { error?: string };

async function send(
  projectId: number,
  path: string,
  body: object | undefined,
  error: string,
): Promise<DeployState> {
  const response = await apiAsUser(
    `/projects/${Number(projectId)}/deployments${path}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    },
  );

  revalidatePath(`/projects/${Number(projectId)}`, "layout");
  return response.ok ? {} : { error };
}

export async function deploy(
  projectId: number,
  _: DeployState,
  form: FormData,
): Promise<DeployState> {
  const body = {
    repository_url: String(form.get("repository_url")).trim(),
    branch: String(form.get("branch")).trim(),
  };

  return send(
    projectId,
    "",
    body,
    "Could not deploy. Use an https:// repository URL and check that Redis is running.",
  );
}

export async function redeploy(projectId: number, id: number) {
  return send(
    projectId,
    `/${Number(id)}/redeploy`,
    undefined,
    "Could not redeploy. Check that Redis is running.",
  );
}

export async function stopDeployment(projectId: number, id: number) {
  return send(
    projectId,
    `/${Number(id)}/stop`,
    undefined,
    "Could not stop it. Check that Docker is running.",
  );
}