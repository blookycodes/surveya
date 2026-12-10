import { DEMO_RECORDS, toRecordSummary } from "@/lib/fixtures";
import type { RecordDetail, RecordSummary } from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type DataSource = "live" | "demo";

export type RecordsResult = {
  source: DataSource;
  records: RecordSummary[];
};

export type RecordResult = {
  source: DataSource;
  record: RecordDetail | null;
};

async function requestJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error(`Request to ${path} failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export async function fetchRecords(): Promise<RecordsResult> {
  try {
    const records = await requestJson<RecordSummary[]>("/api/records");
    return { source: "live", records };
  } catch {
    return { source: "demo", records: DEMO_RECORDS.map(toRecordSummary) };
  }
}

export async function fetchRecord(id: string): Promise<RecordResult> {
  try {
    const record = await requestJson<RecordDetail>(`/api/records/${encodeURIComponent(id)}`);
    return { source: "live", record };
  } catch {
    return { source: "demo", record: DEMO_RECORDS.find((candidate) => candidate.id === id) ?? null };
  }
}

// No demo fallback here: a failed upload must never look saved.
export async function uploadRecord(formData: FormData): Promise<RecordSummary> {
  const response = await fetch(`${API_BASE_URL}/api/records`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Upload failed with status ${response.status}`);
  }

  return (await response.json()) as RecordSummary;
}
