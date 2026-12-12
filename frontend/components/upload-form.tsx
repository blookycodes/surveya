"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useSWRConfig } from "swr";
import { uploadRecord } from "@/lib/api";
import { RECORD_KIND_LABELS } from "@/lib/format";
import type { RecordKind } from "@/lib/types";

const RECORD_KINDS = Object.keys(RECORD_KIND_LABELS) as RecordKind[];

const INPUT_CLASS =
  "w-full rounded-lg border border-border bg-background px-3 py-2.5 text-foreground placeholder:text-muted focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/30";

export function UploadForm() {
  const router = useRouter();
  const { mutate } = useSWRConfig();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const created = await uploadRecord(new FormData(event.currentTarget));
      await mutate("records");
      router.push(`/records/${created.id}`);
    } catch {
      setErrorMessage(
        "The record was not saved. The backend may be unreachable. Check the connection and try again.",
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
        <TextField name="parcelNumber" label="Parcel number" placeholder="SYN-2026-0004" />
        <div className="flex flex-col gap-1.5">
          <label htmlFor="recordKind" className="text-sm font-medium">
            Record type
          </label>
          <select id="recordKind" name="recordKind" required defaultValue="register" className={INPUT_CLASS}>
            {RECORD_KINDS.map((kind) => (
              <option key={kind} value={kind}>
                {RECORD_KIND_LABELS[kind]}
              </option>
            ))}
          </select>
        </div>
        <TextField name="village" label="Village" />
        <TextField name="district" label="District" />
        <TextField name="state" label="State" />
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
      </div>
      {errorMessage && (
        <p role="alert" className="rounded-lg bg-flag-soft px-4 py-3 text-sm text-flag">
          {errorMessage}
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
