"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useSWRConfig } from "swr";
import Link from "next/link";
import { AuthError, ForbiddenError, uploadRecord } from "@/lib/api";

const LANGUAGES = [
  { value: "eng", label: "English" },
  { value: "tam", label: "Tamil" },
  { value: "tel", label: "Telugu" },
  { value: "hin", label: "Hindi" },
];

const INPUT_CLASS =
  "w-full rounded-lg border border-border bg-background px-3 py-2.5 text-foreground placeholder:text-muted focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/30";

export function UploadForm() {
  const router = useRouter();
  const { mutate } = useSWRConfig();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [needsSignIn, setNeedsSignIn] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const created = await uploadRecord(new FormData(event.currentTarget));
      await mutate("records");
      router.push(`/records/${created.id}`);
    } catch (error) {
      setNeedsSignIn(error instanceof AuthError);
      setErrorMessage(
        error instanceof AuthError
          ? "Your session has ended. Sign in as a clerk to upload records."
          : error instanceof ForbiddenError
            ? "Only clerk accounts can upload records."
            : error instanceof Error && error.message !== "Backend unavailable" && error.message !== "Network error"
              ? error.message
              : "The record was not saved. The backend may be unreachable. Check the connection and try again.",
      );
      setIsSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex flex-col gap-6 rounded-xl border border-border bg-surface p-5 sm:p-8"
    >
      <div className="grid gap-5 sm:grid-cols-2">
        <TextField name="village" label="Village" />
        <TextField name="district" label="District" />
        <div className="flex flex-col gap-1.5">
          <label htmlFor="language" className="text-sm font-medium">
            Scan language
          </label>
          <select id="language" name="language" required defaultValue="eng" className={INPUT_CLASS}>
            {LANGUAGES.map((language) => (
              <option key={language.value} value={language.value}>
                {language.label}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-1.5 sm:col-span-2">
          <label htmlFor="file" className="text-sm font-medium">
            Scan or map
          </label>
          <input
            id="file"
            name="file"
            type="file"
            required
            accept="application/pdf,image/png,image/jpeg,image/tiff"
            aria-describedby="file-hint"
            className="text-sm file:mr-4 file:rounded-md file:border-0 file:bg-background file:px-3 file:py-2 file:font-medium file:text-foreground hover:file:bg-border"
          />
          <p id="file-hint" className="text-sm text-muted">
            PDF, PNG, JPEG or TIFF.
          </p>
        </div>
        <div className="flex flex-col gap-1.5 sm:col-span-2">
          <label htmlFor="ownership_history" className="text-sm font-medium">
            Ownership history <span className="font-normal text-muted">(optional JSON list)</span>
          </label>
          <textarea
            id="ownership_history"
            name="ownership_history"
            rows={4}
            defaultValue="[]"
            spellCheck={false}
            className={`${INPUT_CLASS} font-mono text-sm`}
          />
          <p className="text-sm text-muted">
            Each entry: date, seller, buyer, and optionally deceased and mutation_pending.
          </p>
        </div>
      </div>
      {errorMessage && (
        <p role="alert" className="rounded-lg bg-flag-soft px-4 py-3 text-sm text-flag">
          {errorMessage}
          {needsSignIn && (
            <>
              {" "}
              <Link href="/login" className="font-medium underline underline-offset-4">
                Sign in
              </Link>
            </>
          )}
        </p>
      )}
      <div className="flex justify-end">
        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded-lg bg-primary px-5 py-2.5 font-medium text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-60"
        >
          {isSubmitting ? "Saving…" : "Save and validate"}
        </button>
      </div>
    </form>
  );
}

function TextField({ name, label, placeholder }: { name: string; label: string; placeholder?: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={name} className="text-sm font-medium">
        {label}
      </label>
      <input id={name} name={name} type="text" required placeholder={placeholder} className={INPUT_CLASS} />
    </div>
  );
}
