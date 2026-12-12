"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import useSWR, { useSWRConfig } from "swr";
import { fetchMe, logout } from "@/lib/api";

export function AuthControls() {
  const router = useRouter();
  const { mutate } = useSWRConfig();
  const { data: user, isLoading } = useSWR("session", fetchMe, { shouldRetryOnError: false });

  if (isLoading) return null;

  if (!user) {
    return (
      <Link href="/login" className="rounded-md px-3 py-2 transition-colors hover:bg-background">
        Sign in
      </Link>
    );
  }

  async function handleSignOut() {
    await logout();
    await mutate(() => true, undefined, { revalidate: false });
    await mutate("session", null, { revalidate: false });
    router.push("/login");
    router.refresh();
  }

  return (
    <div className="flex items-center gap-2">
      <span className="hidden text-muted sm:inline">
        {user.username}
        {user.role ? ` (${user.role})` : ""}
      </span>
      <button
        type="button"
        onClick={handleSignOut}
        className="rounded-md px-3 py-2 transition-colors hover:bg-background"
      >
        Sign out
      </button>
    </div>
  );
}
