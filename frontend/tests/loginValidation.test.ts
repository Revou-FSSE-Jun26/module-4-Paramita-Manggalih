import { describe, expect, it } from "vitest";
import { validateLoginForm } from "../lib/loginValidation";

describe("validateLoginForm", () => {
  it("accepts valid credentials and trims only the email", () => {
    expect(validateLoginForm("  person@example.com  ", " secret pass ")).toEqual({
      ok: true,
      values: { email: "person@example.com", password: " secret pass " },
    });
  });

  it("rejects an empty email", () => {
    expect(validateLoginForm("   ", "password")).toEqual({
      ok: false,
      errors: { email: "Email wajib diisi." },
    });
  });

  it("rejects an invalid email format", () => {
    expect(validateLoginForm("not-an-email", "password")).toEqual({
      ok: false,
      errors: { email: "Masukkan alamat email yang valid." },
    });
  });

  it("rejects an empty password", () => {
    expect(validateLoginForm("person@example.com", "")).toEqual({
      ok: false,
      errors: { password: "Password wajib diisi." },
    });
  });

  it("returns errors for both missing fields", () => {
    expect(validateLoginForm("", "")).toEqual({
      ok: false,
      errors: {
        email: "Email wajib diisi.",
        password: "Password wajib diisi.",
      },
    });
  });
});