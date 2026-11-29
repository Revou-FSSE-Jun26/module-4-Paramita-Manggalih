import { describe, expect, it } from "vitest";
import {
  extractSafeUser,
  getSessionConfig,
  isAllowedOrigin,
  validateAccessToken,
} from "../lib/sessionServer";

describe("getSessionConfig", () => {
  it("accepts the documented local environment", () => {
    expect(getSessionConfig({
      API_BASE_URL: "http://localhost:5000",
      APP_ORIGIN: "http://localhost:3000",
      SESSION_COOKIE_MAX_AGE: "3600",
    })).toEqual({
      apiBaseUrl: "http://localhost:5000",
      appOrigin: "http://localhost:3000",
      cookieMaxAge: 3600,
    });
  });

  it("rejects a non-positive or malformed cookie lifetime", () => {
    expect(() => getSessionConfig({
      API_BASE_URL: "http://localhost:5000",
      APP_ORIGIN: "http://localhost:3000",
      SESSION_COOKIE_MAX_AGE: "0",
    })).toThrow("SESSION_COOKIE_MAX_AGE");
  });

  it("rejects API base URLs containing a path", () => {
    expect(() => getSessionConfig({
      API_BASE_URL: "http://localhost:5000/api",
      APP_ORIGIN: "http://localhost:3000",
      SESSION_COOKIE_MAX_AGE: "3600",
    })).toThrow("API_BASE_URL");
  });
});

describe("isAllowedOrigin", () => {
  it("accepts only the configured exact origin", () => {
    expect(isAllowedOrigin("http://localhost:3000", "http://localhost:3000")).toBe(true);
    expect(isAllowedOrigin("http://localhost:3001", "http://localhost:3000")).toBe(false);
    expect(isAllowedOrigin("https://localhost:3000", "http://localhost:3000")).toBe(false);
    expect(isAllowedOrigin(null, "http://localhost:3000")).toBe(false);
  });
});

describe("extractSafeUser", () => {
  it("projects only id, name, and email from the backend data envelope", () => {
    expect(extractSafeUser({
      data: {
        id: 7,
        name: "Ada",
        email: "ada@example.com",
        password: "must-not-leak",
        password_hash: "must-not-leak-either",
      },
    })).toEqual({ id: 7, name: "Ada", email: "ada@example.com" });
  });

  it("rejects incomplete profile responses", () => {
    expect(extractSafeUser({ data: { id: 7, email: "ada@example.com" } })).toBeNull();
    expect(extractSafeUser({ error: "not authenticated" })).toBeNull();
  });
});

describe("validateAccessToken", () => {
  const config = {
    apiBaseUrl: "http://localhost:5000",
    appOrigin: "http://localhost:3000",
    cookieMaxAge: 3600,
  };

  it("rejects malformed JWTs without calling the backend", async () => {
    const fetcher: typeof fetch = async () => {
      throw new Error("fetch should not run for malformed tokens");
    };
    await expect(validateAccessToken("not-a-jwt", config, fetcher)).resolves.toEqual({
      ok: false,
      status: 401,
    });
  });

  it("validates the Bearer token against the Flask profile endpoint", async () => {
    const fetcher: typeof fetch = async (input, init) => {
      expect(String(input)).toBe("http://localhost:5000/api/users/me");
      expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer header.payload.signature");
      expect(init?.cache).toBe("no-store");
      return new Response(JSON.stringify({
        data: { id: 7, name: "Ada", email: "ada@example.com", password_hash: "do-not-return" },
      }), { status: 200, headers: { "Content-Type": "application/json" } });
    };

    await expect(validateAccessToken("header.payload.signature", config, fetcher)).resolves.toEqual({
      ok: true,
      user: { id: 7, name: "Ada", email: "ada@example.com" },
    });
  });
});