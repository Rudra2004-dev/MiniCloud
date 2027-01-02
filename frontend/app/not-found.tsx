import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto max-w-md px-6 py-24">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-3 text-muted">
        It may have been deleted, or it belongs to another account.
      </p>
      <Link href="/projects" className="mt-6 inline-block text-brand underline">
        Go to your projects
      </Link>
    </main>
  );
}