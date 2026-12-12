import { DEMO_RECORDS, toRecordSummary } from "@/lib/fixtures";
import type { RecordDetail, RecordSummary, SessionUser } from "@/lib/types";

// All calls go to this app's own /api/* route handlers. They hold the session cookie and talk
// to the FastAPI backend (API_BASE_URL, server-side only), so the browser never sees the JWT
// and no CORS setup is needed for the frontend.

export type DataSource = "live" | "demo";

export type RecordsResult = {
  source: DataSource;
  records: RecordSummary[];
};

export type RecordResult = {
  source: DataSource;
  record: RecordDetail | null;
};

/** The visitor is not signed in, or the session has expired. */
export class AuthError extends Error {}

/** The signed-in user's role is not allowed to do this. */
export class ForbiddenError extends Error {}

/** The Next.js server could not reach the FastAPI backend. */
export class BackendUnreachableError extends Error {}

async function request(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(path, { cache: "no-store", ...init });
  } catch {
    throw new BackendUnreachableError("Network error");
  }
  if (response.status === 401) throw new AuthError("Not signed in");
  if (response.status === 403) throw new ForbiddenError(await detailOf(response, "Not allowed"));
  if (response.status >= 500) throw new BackendUnreachableError("Backend unavailable");
  return response;
}

async function detailOf(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    return typeof body.detail === "string" ? body.detail : fallback;
  } catch {
    return fallback;
  }
}

export async function fetchRecords(): Promise<RecordsResult> {
  try {
    const response = await request("/api/records");
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
    return { source: "live", records: (await response.json()) as RecordSummary[] };
  } catch (error) {
    // Demo data only when the backend is down. Auth problems must surface, not hide.
    if (error instanceof BackendUnreachableError) {
      return { source: "demo", records: DEMO_RECORDS.map(toRecordSummary) };
    }
    throw error;
  }
}

export async function fetchRecord(id: string): Promise<RecordResult> {
  try {
    const response = await request(`/api/records/${encodeURIComponent(id)}`);
    if (response.status === 404) return { source: "live", record: null };
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
    return { source: "live", record: (await response.json()) as RecordDetail };
  } catch (error) {
    if (error instanceof BackendUnreachableError) {
      return { source: "demo", record: DEMO_RECORDS.find((candidate) => candidate.id === id) ?? null };
    }
    throw error;
  }
}

// No demo fallback here: a failed upload must never look saved.
export async function uploadRecord(formData: FormData): Promise<RecordSummary> {
  const response = await request("/api/records", { method: "POST", body: formData });
  if (!response.ok) throw new Error(await detailOf(response, "The upload was not accepted"));
  return (await response.json()) as RecordSummary;
}

export async function login(username: string, password: string): Promise<SessionUser> {
  let response: Response;
  try {
    response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  } catch {
    throw new BackendUnreachableError("Network error");
  }
  if (response.status >= 500) throw new BackendUnreachableError("Backend unavailable");
  if (!response.ok) throw new Error(await detailOf(response, "Sign-in failed"));
  return (await response.json()) as SessionUser;
}

export async function logout(): Promise<void> {
  await fetch("/api/auth/logout", { method: "POST" });
}

/** The signed-in user, or null when signed out or the backend is unreachable. */
export async function fetchMe(): Promise<SessionUser | null> {
  try {
    const response = await fetch("/api/auth/me", { cache: "no-store" });
    return response.ok ? ((await response.json()) as SessionUser) : null;
  } catch {
    return null;
  }
}
