"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="mx-auto max-w-md px-6 py-24">
      <h1 className="text-2xl font-semibold">Something went wrong</h1>
      <p className="mt-3 text-muted">
        The dashboard couldn’t load this page. Check that the API is running,
        then try again.
      </p>
      <button
        className="mt-6 rounded-md bg-brand px-4 py-2 font-medium text-white"
        onClick={() => {
          reset();
          window.location.reload();
        }}
      >
        Try again
      </button>
    </main>
  );
}