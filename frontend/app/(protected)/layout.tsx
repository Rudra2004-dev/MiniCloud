import { logout } from "@/app/actions/auth";
import { requireUser } from "@/lib/session";

export default async function ProtectedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const user = await requireUser();

  return (
    <>
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-white px-6 py-3">
        <span className="font-bold text-brand">MiniCloud</span>
        <div className="flex items-center gap-4">
          <span className="text-muted">{user.email}</span>
          <form action={logout}>
            <button className="rounded-md border border-line px-3 py-1">
              Log out
            </button>
          </form>
        </div>
      </header>
      <main className="mx-auto max-w-4xl px-6 py-10">{children}</main>
    </>
  );
}