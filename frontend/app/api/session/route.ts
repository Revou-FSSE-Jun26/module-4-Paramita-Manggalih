import { cookies } from "next/headers";
import {
  getSessionConfig,
  isAllowedOrigin,
  SESSION_COOKIE_NAME,
  validateAccessToken,
} from "@/lib/sessionServer";

const noStoreHeaders = { "Cache-Control": "no-store, max-age=0" };

function jsonError(message: string, status: number): Response {
  return Response.json({ error: message }, { status, headers: noStoreHeaders });
}

function cookieOptions(maxAge: number) {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax" as const,
    path: "/",
    maxAge,
  };
}

function mapValidationFailure(status: number): { message: string; status: number } {
  if (status === 401 || status === 422) {
    return { message: "Invalid or expired access token", status: 401 };
  }
  if (status === 404) {
    return { message: "Backend profile validation endpoint is not available yet", status: 503 };
  }
  if (status >= 500 || status === 502) {
    return { message: "Backend session validation is temporarily unavailable", status: 503 };
  }
  return { message: "Unable to validate access token with backend", status: 502 };
}

export async function POST(request: Request): Promise<Response> {
  let config: ReturnType<typeof getSessionConfig>;
  try {
    config = getSessionConfig();
  } catch {
    return jsonError("Session configuration is invalid", 500);
  }

  if (!isAllowedOrigin(request.headers.get("origin"), config.appOrigin)) {
    return jsonError("Origin is not allowed", 403);
  }
  if (!request.headers.get("content-type")?.toLowerCase().includes("application/json")) {
    return jsonError("Content-Type must be application/json", 415);
  }

  const body: unknown = await request.json().catch(() => null);
  if (typeof body !== "object" || body === null || Array.isArray(body)) {
    return jsonError("Invalid request body", 400);
  }
  const token = (body as Record<string, unknown>).access_token;
  if (typeof token !== "string" || token.length === 0 || token.length > 8192) {
    return jsonError("A valid access_token is required", 400);
  }

  try {
    const validation = await validateAccessToken(token, config);
    if (!validation.ok) {
      const failure = mapValidationFailure(validation.status);
      return jsonError(failure.message, failure.status);
    }

    const cookieStore = await cookies();
    cookieStore.set(SESSION_COOKIE_NAME, token, cookieOptions(config.cookieMaxAge));

    // The token is not echoed by POST /api/session. Only the safe profile is returned.
    return Response.json({ data: { user: validation.user } }, { status: 200, headers: noStoreHeaders });
  } catch {
    return jsonError("Backend session validation is temporarily unavailable", 503);
  }
}

export async function GET(): Promise<Response> {
  let config: ReturnType<typeof getSessionConfig>;
  try {
    config = getSessionConfig();
  } catch {
    return jsonError("Session configuration is invalid", 500);
  }

  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!token) return jsonError("No active session", 401);

  try {
    const validation = await validateAccessToken(token, config);
    if (!validation.ok) {
      if (validation.status === 401 || validation.status === 422) {
        cookieStore.set(SESSION_COOKIE_NAME, "", cookieOptions(0));
        return jsonError("Session is invalid or expired", 401);
      }
      const failure = mapValidationFailure(validation.status);
      return jsonError(failure.message, failure.status);
    }

    return Response.json(
      { data: { access_token: token, user: validation.user } },
      { status: 200, headers: noStoreHeaders },
    );
  } catch {
    return jsonError("Backend session validation is temporarily unavailable", 503);
  }
}