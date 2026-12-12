import { NextResponse } from "next/server";
import {
  SESSION_MAX_AGE_SECONDS,
  TOKEN_COOKIE,
  backendFetch,
  failureResponse,
  sessionCookieOptions,
} from "@/lib/backend";

export async function POST(request: Request) {
  const body = (await request.json().catch(() => null)) as {
    username?: unknown;
    password?: unknown;
  } | null;
  const username = typeof body?.username === "string" ? body.username.trim() : "";
  const password = typeof body?.password === "string" ? body.password : "";
  if (!username || !password) {
    return NextResponse.json({ detail: "Username and password are required" }, { status: 400 });
  }

  try {
    const tokenResponse = await backendFetch("/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ username, password }),
    });
    if (tokenResponse.status === 401) {
      return NextResponse.json({ detail: "Incorrect username or password" }, { status: 401 });
    }
    if (!tokenResponse.ok) return failureResponse(null, tokenResponse);

    const { access_token: token } = (await tokenResponse.json()) as { access_token: string };
    const meResponse = await backendFetch("/auth/me", {}, token);
    const me = meResponse.ok ? ((await meResponse.json()) as { username: string; role: string }) : null;

    const response = NextResponse.json({ username: me?.username ?? username, role: me?.role ?? null });
    response.cookies.set(TOKEN_COOKIE, token, {
      ...sessionCookieOptions(),
      maxAge: SESSION_MAX_AGE_SECONDS,
    });
    return response;
  } catch (error) {
    return failureResponse(error);
  }
}
