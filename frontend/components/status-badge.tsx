const colors: Record<string, string> = {
  running: "bg-green-100 text-green-900",
  failed: "bg-red-100 text-red-900",
  stopped: "bg-gray-200 text-gray-800",
};

export function StatusBadge({ status }: { status: string }) {
  const color = colors[status] ?? "bg-amber-100 text-amber-900";

  return <span className={`rounded px-2 py-0.5 ${color}`}>{status}</span>;
}