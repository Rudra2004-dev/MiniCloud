"use server";

import { revalidatePath } from "next/cache";

import { apiAsUser } from "@/lib/session";

export type EnvState = { error?: string; saved?: boolean };

export async function setVariable(
  projectId: number,
  _: EnvState,
  form: FormData,
): Promise<EnvState> {
  const response = await apiAsUser(`/projects/${Number(projectId)}/env`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      key: String(form.get("key")).trim(),
      value: String(form.get("value")),
    }),
  });

  if (!response.ok) {
    return {
      error:
        response.status === 503
          ? "Set ENV_ENCRYPTION_KEY in the backend’s .env file, then restart it."
          : "Use letters, numbers and underscores for the name, not starting with a number.",
    };
  }

  revalidatePath(`/projects/${Number(projectId)}/env`);
  return { saved: true };
}

export async function deleteVariable(
  projectId: number,
  id: number,
): Promise<EnvState> {
  const response = await apiAsUser(
    `/projects/${Number(projectId)}/env/${Number(id)}`,
    { method: "DELETE" },
  );

  revalidatePath(`/projects/${Number(projectId)}/env`);
  return response.ok ? {} : { error: "Could not delete the variable." };
}