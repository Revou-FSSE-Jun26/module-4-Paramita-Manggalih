export const SESSION_COOKIE_NAME = "rt_session";

export type SafeUser = {
  id: string | number;
  name: string;
  email: string;
};

export type SessionConfig = {
  apiBaseUrl: string;
  appOrigin: string;
  cookieMaxAge: number;
};

export type TokenValidationResult =
  | { ok: true; user: SafeUser }
  | { ok: false; status: number };

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

type SessionEnvironment = Record<string, string | undefined>;

export function getSessionConfig(env: SessionEnvironment = process.env): SessionConfig {
  const rawApiBase = env.API_BASE_URL?.trim();
  const rawAppOrigin = env.APP_ORIGIN?.trim();
  const rawMaxAge = env.SESSION_COOKIE_MAX_AGE?.trim() || "3600";

  if (!rawApiBase || !rawAppOrigin) {
    throw new Error("API_BASE_URL and APP_ORIGIN must be configured");
  }

  let apiUrl: URL;
  let appUrl: URL;
  try {
    apiUrl = new URL(rawApiBase);
    appUrl = new URL(rawAppOrigin);
  } catch {
    throw new Error("API_BASE_URL or APP_ORIGIN is not a valid URL");
  }

  const allowedProtocols = ["http:", "https:"];
  if (!allowedProtocols.includes(apiUrl.protocol) || apiUrl.pathname !== "/" || apiUrl.search || apiUrl.hash) {
    throw new Error("API_BASE_URL must be an HTTP(S) origin without a path, query, or fragment");
  }
  if (!allowedProtocols.includes(appUrl.protocol) || appUrl.pathname !== "/" || appUrl.search || appUrl.hash) {
    throw new Error("APP_ORIGIN must be an HTTP(S) origin without a path, query, or fragment");
  }
  if (!/^\d+$/.test(rawMaxAge)) {
    throw new Error("SESSION_COOKIE_MAX_AGE must be a positive integer");
  }

  const cookieMaxAge = Number(rawMaxAge);
  if (!Number.isSafeInteger(cookieMaxAge) || cookieMaxAge <= 0) {
    throw new Error("SESSION_COOKIE_MAX_AGE must be a positive integer");
  }

  return {
    apiBaseUrl: apiUrl.origin,
    appOrigin: appUrl.origin,
    cookieMaxAge,
  };
}

export function isAllowedOrigin(originHeader: string | null, trustedOrigin: string): boolean {
  if (!originHeader) return false;
  try {
    const received = new URL(originHeader);
    const trusted = new URL(trustedOrigin);
    return received.origin === trusted.origin && received.origin !== "null";
  } catch {
    return false;
  }
}

export function extractSafeUser(payload: unknown): SafeUser | null {
  if (!isRecord(payload) || !isRecord(payload.data)) return null;
  const candidate = payload.data;
  const validId = (typeof candidate.id === "string" && candidate.id.trim().length > 0)
    || (typeof candidate.id === "number" && Number.isFinite(candidate.id));

  if (
    !validId
    || typeof candidate.name !== "string"
    || candidate.name.trim().length === 0
    || typeof candidate.email !== "string"
    || candidate.email.trim().length === 0
  ) {
    return null;
  }

  // Explicit projection prevents password/hash or unrelated backend fields from
  // crossing the session boundary into the browser.
  return {
    id: candidate.id as string | number,
    name: candidate.name,
    email: candidate.email,
  };
}

export async function validateAccessToken(
  token: string,
  config: SessionConfig,
  fetcher: typeof fetch = fetch,
): Promise<TokenValidationResult> {
  if (!/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)) {
    return { ok: false, status: 401 };
  }

  const response = await fetcher(`${config.apiBaseUrl}/api/users/me`, {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    cache: "no-store",
    redirect: "error",
  });

  if (!response.ok) {
    return { ok: false, status: response.status };
  }

  const payload: unknown = await response.json().catch(() => null);
  const user = extractSafeUser(payload);
  if (!user) return { ok: false, status: 502 };
  return { ok: true, user };
}