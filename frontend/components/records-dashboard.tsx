"use client";

import Link from "next/link";
import { useState } from "react";
import useSWR from "swr";
import { DemoNotice } from "@/components/demo-notice";
import { SignInPrompt } from "@/components/sign-in-prompt";
import { StatusBadge } from "@/components/status-badge";
import { StatusSummary } from "@/components/status-summary";
import { AuthError, ForbiddenError, fetchRecords } from "@/lib/api";
import { formatDate, recordKindLabel } from "@/lib/format";
import type { RecordSummary, ValidationStatus } from "@/lib/types";

type StatusFilter = ValidationStatus | "all";

const FILTERS: { value: StatusFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "flag", label: "Flagged" },
  { value: "warn", label: "Needs review" },
  { value: "pass", label: "Passed" },
];

export function RecordsDashboard() {
  const { data, error, isLoading } = useSWR("records", fetchRecords, { shouldRetryOnError: false });
  const [filter, setFilter] = useState<StatusFilter>("all");

  if (isLoading) {
    return (
      <p role="status" className="text-muted">
        Loading records…
      </p>
    );
  }

  if (error instanceof AuthError) {
    return <SignInPrompt message="Sign in to view land records." />;
  }

  if (error instanceof ForbiddenError) {
    return (
      <p role="alert" className="text-flag">
        This account cannot view records. Sign in as a clerk or officer.
      </p>
    );
  }

  if (error || !data) {
    return (
      <p role="alert" className="text-flag">
        Records could not be loaded.
      </p>
    );
  }

  const visibleRecords =
    filter === "all" ? data.records : data.records.filter((record) => record.status === filter);

  return (
    <div className="flex flex-col gap-6">
      {data.source === "demo" && <DemoNotice />}
      <StatusSummary records={data.records} />
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div role="group" aria-label="Filter by status" className="flex flex-wrap gap-2">
          {FILTERS.map((option) => {
            const isActive = filter === option.value;

            return (
              <button
                key={option.value}
                type="button"
                aria-pressed={isActive}
                onClick={() => setFilter(option.value)}
                className={`rounded-full border px-3.5 py-1.5 text-sm transition-colors ${
                  isActive
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-surface text-foreground hover:border-primary"
                }`}
              >
                {option.label}
              </button>
            );
          })}
        </div>
        <p className="text-sm text-muted">
          Showing {visibleRecords.length} of {data.records.length} records
        </p>
      </div>
      {visibleRecords.length === 0 ? (
        <p className="rounded-xl border border-dashed border-border bg-surface p-6 text-center text-muted">
          No records match this filter.
        </p>
      ) : (
        <RecordList records={visibleRecords} />
      )}
    </div>
  );
}

function RecordList({ records }: { records: RecordSummary[] }) {
  return (
    <ul className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-surface">
      {records.map((record) => (
        <li key={record.id}>
          <Link
            href={`/records/${record.id}`}
            className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1 px-4 py-4 transition-colors hover:bg-background sm:grid-cols-[minmax(0,2fr)_minmax(0,1.4fr)_auto_auto] sm:px-6"
          >
            <span className="flex min-w-0 flex-col">
              <span className="truncate font-mono text-sm font-medium">{record.parcelNumber}</span>
              <span className="truncate text-sm text-muted">
                {record.village}, {record.district}
              </span>
            </span>
            <span className="hidden truncate text-sm text-muted sm:block">
              {recordKindLabel(record.recordKind)}
            </span>
            <time dateTime={record.receivedAt} className="hidden text-sm text-muted sm:block">
              {formatDate(record.receivedAt)}
            </time>
            <StatusBadge status={record.status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
