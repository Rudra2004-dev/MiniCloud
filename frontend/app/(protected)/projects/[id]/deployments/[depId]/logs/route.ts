import { apiAsUser } from "@/lib/session";

/** Passes FastAPI's log stream to the browser, adding the token from the cookie. */
export async function GET(
  request: Request,
  { params }: { params: Promise<{ id: string; depId: string }> },
) {
  const { id, depId } = await params;

  if (!/^\d+$/.test(id) || !/^\d+$/.test(depId)) {
    return new Response("Not found", { status: 404 });
  }

  const upstream = await apiAsUser(`/projects/${id}/deployments/${depId}/logs`, {
    signal: request.signal,
  });

  return new Response(upstream.body, {
    status: upstream.status,
    headers: {
      "Content-Type": upstream.headers.get("Content-Type") ?? "text/plain",
      "Cache-Control": "no-cache, no-transform",
    },
  });
}