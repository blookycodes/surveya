import type { Metadata } from "next";
import { LoginForm } from "@/components/login-form";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <main
      id="main"
      className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-8 px-4 py-8 sm:px-6 sm:py-10 lg:px-8"
    >
      <header className="flex flex-col gap-2">
        <h1 className="text-fluid-display">Sign in</h1>
        <p className="max-w-2xl text-muted">
          Use a clerk or officer account to view and upload land records. The session lasts one hour.
        </p>
      </header>
      <div className="w-full max-w-md">
        <LoginForm />
      </div>
    </main>
  );
}
