import { NextResponse } from "next/server";
import {
  type BackendAuditEntry,
  type BackendRecord,
  backendFetch,
  failureResponse,
  getToken,
  toRecordDetail,
} from "@/lib/backend";

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return NextResponse.json({ detail: "Record not found" }, { status: 404 });

  const token = await getToken();
  if (!token) return NextResponse.json({ detail: "Not signed in" }, { status: 401 });

  try {
    const [recordResponse, auditResponse] = await Promise.all([
      backendFetch(`/records/${id}`, {}, token),
      backendFetch(`/records/${id}/audit`, {}, token),
    ]);
    if (!recordResponse.ok) return failureResponse(null, recordResponse);

    const record = (await recordResponse.json()) as BackendRecord;
    const audit = auditResponse.ok ? ((await auditResponse.json()) as BackendAuditEntry[]) : [];
    return NextResponse.json(toRecordDetail(record, audit));
  } catch (error) {
    return failureResponse(error);
  }
}
