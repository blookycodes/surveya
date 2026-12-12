"use client";

import Link from "next/link";
import useSWR from "swr";
import { AuditChain } from "@/components/audit-chain";
import { DemoNotice } from "@/components/demo-notice";
import { SignInPrompt } from "@/components/sign-in-prompt";
import { ExtractedFields } from "@/components/extracted-fields";
import { StatusBadge } from "@/components/status-badge";
import { ValidationRules } from "@/components/validation-rules";
import { AuthError, fetchRecord } from "@/lib/api";
import { formatDate, recordKindLabel } from "@/lib/format";

export function RecordDetailView({ recordId }: { recordId: string }) {
  const { data, error, isLoading } = useSWR(`record/${recordId}`, () => fetchRecord(recordId), {
    shouldRetryOnError: false,
    // Uploads are processed in the background; keep refreshing until extraction finishes.
    refreshInterval: (latest) => (latest?.record?.processing ? 2000 : 0),
  });

  if (isLoading) {
    return (
      <p role="status" className="text-muted">
        Loading record…
      </p>
    );
  }

  if (error instanceof AuthError) {
    return <SignInPrompt message="Sign in to view this record." />;
  }

  if (error || !data) {
    return (
      <p role="alert" className="text-flag">
        This record could not be loaded.
      </p>
    );
  }

  if (!data.record) {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-lg font-medium">No record matches this ID.</p>
        <Link href="/" className="text-sm font-medium text-primary underline-offset-4 hover:underline">
          Back to all records
        </Link>
      </div>
    );
  }

  const { record } = data;

  return (
    <div className="flex flex-col gap-8">
      {data.source === "demo" && <DemoNotice />}
      <header className="flex flex-col gap-3">
        <Link href="/" className="w-fit text-sm font-medium text-primary underline-offset-4 hover:underline">
          Back to all records
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="font-mono text-fluid-display break-all">{record.parcelNumber}</h1>
          <StatusBadge status={record.status} />
        </div>
        <p className="text-muted">
          {[record.village, record.district, record.state].filter(Boolean).join(", ")} ·{" "}
          {recordKindLabel(record.recordKind)} · Received {formatDate(record.receivedAt)}
        </p>
        {record.processing && (
          <p role="status" className="text-sm text-muted">
            Extraction and validation are still running. This page refreshes automatically.
          </p>
        )}
      </header>
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <ExtractedFields fields={record.extractedFields} />
        <ValidationRules rules={record.rules} />
      </div>
      <AuditChain entries={record.audit} verifiable={record.auditVerifiable ?? true} />
    </div>
  );
}
