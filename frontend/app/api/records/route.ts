import { NextResponse } from "next/server";
import {
  type BackendRecord,
  backendFetch,
  failureResponse,
  getToken,
  toRecordSummary,
} from "@/lib/backend";

const NOT_SIGNED_IN = { detail: "Not signed in" };

export async function GET() {
  const token = await getToken();
  if (!token) return NextResponse.json(NOT_SIGNED_IN, { status: 401 });

  try {
    const response = await backendFetch("/records?size=100", {}, token);
    if (!response.ok) return failureResponse(null, response);
    const page = (await response.json()) as { items: BackendRecord[] };
    return NextResponse.json(page.items.map(toRecordSummary));
  } catch (error) {
    return failureResponse(error);
  }
}

export async function POST(request: Request) {
  const token = await getToken();
  if (!token) return NextResponse.json(NOT_SIGNED_IN, { status: 401 });

  const incoming = await request.formData().catch(() => null);
  const file = incoming?.get("file");
  if (!incoming || !(file instanceof File) || file.size === 0) {
    return NextResponse.json({ detail: "A scan file is required" }, { status: 400 });
  }

  const outgoing = new FormData();
  outgoing.set("file", file, file.name);
  outgoing.set("village", String(incoming.get("village") ?? "").trim());
  outgoing.set("district", String(incoming.get("district") ?? "").trim());
  outgoing.set("language", String(incoming.get("language") || "eng"));
  outgoing.set("ownership_history", String(incoming.get("ownership_history") || "[]"));

  try {
    const response = await backendFetch("/records/upload", { method: "POST", body: outgoing }, token);
    if (!response.ok) return failureResponse(null, response);
    const record = (await response.json()) as BackendRecord;
    return NextResponse.json(toRecordSummary(record), { status: 201 });
  } catch (error) {
    return failureResponse(error);
  }
}
