export type ApiEnvelope<T> = { data: T };
export type ApiErrorEnvelope = { error: string };

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export type ApiRequestOptions = Omit<RequestInit, "body" | "headers"> & {
  accessToken?: string | null;
  body?: unknown;
  headers?: HeadersInit;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export async function apiRequestAtBase<T>(
  baseUrl: string,
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  let parsedBase: URL;
  try {
    parsedBase = new URL(baseUrl);
  } catch {
    throw new ApiError("API base URL is not configured correctly", 500);
  }

  if (parsedBase.protocol !== "http:" && parsedBase.protocol !== "https:") {
    throw new ApiError("API base URL must use HTTP or HTTPS", 500);
  }

  const normalizedPath = path.replace(/^\/+/, "");
  const url = new URL(normalizedPath, `${parsedBase.origin}/`);
  const { accessToken, body, headers: suppliedHeaders, ...requestOptions } = options;
  const headers = new Headers(suppliedHeaders);
  headers.set("Accept", "application/json");

  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  if (body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(url, {
    ...requestOptions,
    method: requestOptions.method ?? (body === undefined ? "GET" : "POST"),
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "omit",
    cache: requestOptions.cache ?? "no-store",
  });

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const message = isRecord(payload) && typeof payload.error === "string"
      ? payload.error
      : `API request failed with status ${response.status}`;
    throw new ApiError(message, response.status);
  }

  if (!isRecord(payload) || !("data" in payload)) {
    throw new ApiError("API returned an invalid response envelope", response.status);
  }

  return payload.data as T;
}

export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!baseUrl) {
    throw new ApiError("NEXT_PUBLIC_API_BASE_URL is not configured", 500);
  }
  return apiRequestAtBase<T>(baseUrl, path, options);
}