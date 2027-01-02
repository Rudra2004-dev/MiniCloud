"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { apiAsUser } from "@/lib/session";

export type ProjectState = { error?: string; saved?: boolean };

function readFields(form: FormData) {
  return {
    name: String(form.get("name")).trim(),
    description: String(form.get("description")).trim() || null,
  };
}

function sendJson(path: string, method: string, body: object) {
  return apiAsUser(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export async function createProject(
  _: ProjectState,
  form: FormData,
): Promise<ProjectState> {
  const response = await sendJson("/projects", "POST", readFields(form));

  if (!response.ok) {
    return { error: "Could not create the project. Give it a name and try again." };
  }

  revalidatePath("/projects");
  return { saved: true };
}

export async function updateProject(
  id: number,
  _: ProjectState,
  form: FormData,
): Promise<ProjectState> {
  const response = await sendJson(
    `/projects/${Number(id)}`,
    "PATCH",
    readFields(form),
  );

  if (!response.ok) {
    return { error: "Could not save your changes. Give it a name and try again." };
  }

  revalidatePath("/projects", "layout");
  return { saved: true };
}

export async function deleteProject(id: number): Promise<ProjectState> {
  const response = await apiAsUser(`/projects/${Number(id)}`, { method: "DELETE" });

  if (!response.ok) {
    return { error: "Could not delete the project. Check that Docker is running." };
  }

  revalidatePath("/projects");
  redirect("/projects");
}

export async function setDomain(
  id: number,
  _: ProjectState,
  form: FormData,
): Promise<ProjectState> {
  const domain = String(form.get("domain")).trim().toLowerCase();

  // An empty field removes the custom domain.
  const response = await sendJson(`/projects/${Number(id)}/domain`, "PUT", {
    domain: domain || null,
  });

  if (response.status === 409) {
    return { error: "Another project already uses that domain." };
  }
  if (response.status === 422) {
    return {
      error: "Enter a domain like app.example.com. MiniCloud’s own addresses are reserved.",
    };
  }
  if (!response.ok) return { error: "Could not save the domain. Try again." };

  revalidatePath(`/projects/${Number(id)}`, "layout");
  return { saved: true };
}