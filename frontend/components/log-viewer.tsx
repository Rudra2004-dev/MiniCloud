"use client";

import { useEffect, useState } from "react";

type Props = { projectId: number; id: number };

export function LogViewer({ projectId, id }: Props) {
  const [logs, setLogs] = useState("");
  const [note, setNote] = useState("Connecting…");

  useEffect(() => {
    const source = new EventSource(
      `/api/projects/${projectId}/deployments/${id}/logs`,
    );

    source.onopen = () => setNote("Live");
    source.onmessage = (event) => setLogs(JSON.parse(event.data));
    source.onerror = () => setNote("Disconnected. Reload the page to try again.");
    source.addEventListener("end", () => {
      setNote("The app has stopped.");
      source.close();
    });

    return () => source.close();
  }, [projectId, id]);

  return (
    <section>
      <div className="mb-2 flex items-center justify-between gap-3">
        <h2 className="text-lg font-semibold">Logs</h2>
        <span role="status" className="text-muted">
          {note}
        </span>
      </div>
      {/* Reversed column keeps the view pinned to the newest line. */}
      <div className="flex max-h-96 flex-col-reverse overflow-auto rounded-md bg-ink p-4 text-white">
        <pre className="font-mono text-sm whitespace-pre-wrap">
          {logs || "No output yet."}
        </pre>
      </div>
    </section>
  );
}