import { NextResponse } from "next/server";
import { backendFetch, failureResponse, getToken } from "@/lib/backend";

export async function GET() {
  const token = await getToken();
  if (!token) return NextResponse.json({ detail: "Not signed in" }, { status: 401 });

  try {
    const response = await backendFetch("/auth/me", {}, token);
    if (!response.ok) return failureResponse(null, response);
    const { username, role } = (await response.json()) as { username: string; role: string };
    return NextResponse.json({ username, role });
  } catch (error) {
    return failureResponse(error);
  }
}
