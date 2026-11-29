import "server-only";

import { cookies } from "next/headers";
import { apiRequestAtBase, type ApiRequestOptions } from "@/lib/apiClient";
import { SESSION_COOKIE_NAME } from "@/lib/sessionServer";

export async function serverApiRequest<T>(
  path: string,
  options: Omit<ApiRequestOptions, "accessToken"> = {},
): Promise<T> {
  const apiBaseUrl = process.env.API_BASE_URL;
  if (!apiBaseUrl) {
    throw new Error("API_BASE_URL is not configured for server-side requests");
  }

  const token = (await cookies()).get(SESSION_COOKIE_NAME)?.value;
  if (!token) {
    throw new Error("Authentication required");
  }

  return apiRequestAtBase<T>(apiBaseUrl, path, {
    ...options,
    accessToken: token,
    cache: "no-store",
  });
}