// Server-side helpers for the /api/* route handlers. Never import this from client components:
// it reads the session cookie and talks to the FastAPI backend directly.
import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import type {
  AuditEntry,
  ExtractedField,
  RecordDetail,
  RecordSummary,
  RuleResult,
  ValidationStatus,
} from "@/lib/types";

export const TOKEN_COOKIE = "surveya_token";

// Match the backend's ACCESS_TOKEN_EXPIRE_MINUTES (default 60).
export const SESSION_MAX_AGE_SECONDS = Number(process.env.SESSION_MAX_AGE_SECONDS ?? 3600);

const BACKEND_URL = (process.env.API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");

export class BackendUnreachableError extends Error {}

export async function getToken(): Promise<string | null> {
  return (await cookies()).get(TOKEN_COOKIE)?.value ?? null;
}

export async function backendFetch(
  path: string,
  init: RequestInit = {},
  token?: string | null,
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  try {
    return await fetch(`${BACKEND_URL}${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new BackendUnreachableError("Backend unreachable");
  }
}

export function sessionCookieOptions() {
  return {
    httpOnly: true,
    sameSite: "lax" as const,
    secure: process.env.NODE_ENV === "production",
    path: "/",
  };
}

/** Turns a failed backend response or a thrown error into the response the browser should see. */
export async function failureResponse(error: unknown, backendResponse?: Response) {
  if (backendResponse) {
    const detail = await readDetail(backendResponse);
    if (backendResponse.status === 401) {
      const response = NextResponse.json({ detail: "Not signed in" }, { status: 401 });
      response.cookies.delete(TOKEN_COOKIE);
      return response;
    }
    if (backendResponse.status === 403 || backendResponse.status === 404) {
      return NextResponse.json({ detail }, { status: backendResponse.status });
    }
    if (backendResponse.status >= 400 && backendResponse.status < 500) {
      return NextResponse.json({ detail }, { status: 400 });
    }
    return NextResponse.json({ detail: "Backend error" }, { status: 502 });
  }
  if (error instanceof BackendUnreachableError) {
    return NextResponse.json({ detail: "Backend unreachable" }, { status: 502 });
  }
  return NextResponse.json({ detail: "Unexpected error" }, { status: 500 });
}

async function readDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    return typeof body.detail === "string" ? body.detail : "The request was not accepted";
  } catch {
    return "The request was not accepted";
  }
}

// ---- Backend response shapes (see app/schemas.py) ----

type BackendField = { id: number; name: string; value: string; confidence: number };
type BackendCheck = { id: number; type: string; result: ValidationStatus; detail: string };
export type BackendRecord = {
  id: number;
  village: string;
  district: string;
  status: string;
  created_at: string;
  fields: BackendField[];
  checks: BackendCheck[];
};
export type BackendAuditEntry = {
  id: number;
  actor: string;
  action: string;
  timestamp: string;
  prev_hash: string;
  hash: string;
};

const FIELD_LABELS: Record<string, string> = {
  owner: "Owner name",
  survey_no: "Survey number",
  area: "Area",
  encumbrance: "Encumbrance",
};

const CHECK_TITLES: Record<string, string> = {
  area: "Area agrees with cadastral map",
  boundary: "Boundary check",
  ownership_chain: "Ownership chain",
  overlap: "Parcel overlap",
  alteration: "Alteration and extraction confidence",
};

const PROCESSING_STATUSES = new Set(["captured", "extracted"]);

function deriveStatus(record: BackendRecord): ValidationStatus {
  if (record.status === "rejected" || record.checks.some((c) => c.result === "flag")) return "flag";
  if (
    PROCESSING_STATUSES.has(record.status) ||
    ["needs_review", "resurvey"].includes(record.status) ||
    record.checks.some((c) => c.result === "warn")
  ) {
    return "warn";
  }
  return "pass";
}

export function toRecordSummary(record: BackendRecord): RecordSummary {
  const surveyNo = record.fields.find((f) => f.name === "survey_no")?.value;
  return {
    id: String(record.id),
    parcelNumber: surveyNo || `Record ${record.id}`,
    village: record.village,
    district: record.district,
    receivedAt: record.created_at,
    status: deriveStatus(record),
    processing: PROCESSING_STATUSES.has(record.status),
  };
}

export function toRecordDetail(record: BackendRecord, audit: BackendAuditEntry[]): RecordDetail {
  const extractedFields: ExtractedField[] = record.fields.map((f) => ({
    label: FIELD_LABELS[f.name] ?? f.name,
    value: f.value,
    confidence: f.confidence,
  }));
  const rules: RuleResult[] = record.checks.map((c) => ({
    ruleId: `${c.type}-${c.id}`,
    title: CHECK_TITLES[c.type] ?? c.type,
    status: c.result,
    detail: c.detail,
  }));
  const entries: AuditEntry[] = audit.map((e) => ({
    sequence: e.id,
    action: e.action,
    actor: e.actor,
    occurredAt: e.timestamp,
    previousHash: e.prev_hash,
    hash: e.hash,
  }));
  return {
    ...toRecordSummary(record),
    extractedFields,
    rules,
    audit: entries,
    auditVerifiable: false,
  };
}
