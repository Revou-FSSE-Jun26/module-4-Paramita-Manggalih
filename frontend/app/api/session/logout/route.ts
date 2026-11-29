import { cookies } from "next/headers";
import {
  getSessionConfig,
  isAllowedOrigin,
  SESSION_COOKIE_NAME,
} from "@/lib/sessionServer";

const noStoreHeaders = { "Cache-Control": "no-store, max-age=0" };

export async function POST(request: Request): Promise<Response> {
  let config: ReturnType<typeof getSessionConfig>;
  try {
    config = getSessionConfig();
  } catch {
    return Response.json({ error: "Session configuration is invalid" }, { status: 500, headers: noStoreHeaders });
  }

  if (!isAllowedOrigin(request.headers.get("origin"), config.appOrigin)) {
    return Response.json({ error: "Origin is not allowed" }, { status: 403, headers: noStoreHeaders });
  }

  const cookieStore = await cookies();
  cookieStore.set(SESSION_COOKIE_NAME, "", {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: 0,
  });

  return Response.json({ data: { logged_out: true } }, { status: 200, headers: noStoreHeaders });
}