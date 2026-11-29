import { describe, expect, it } from "vitest";
import { validateRegisterForm } from "../lib/registerValidation";

describe("validateRegisterForm", () => {
  it("accepts valid values and trims name and email only", () => {
    expect(validateRegisterForm("  RevoTask User  ", "  user@example.com  ", " secret pass ")).toEqual({
      ok: true,
      values: { name: "RevoTask User", email: "user@example.com", password: " secret pass " },
    });
  });

  it("rejects an empty name", () => {
    expect(validateRegisterForm("  ", "user@example.com", "password123")).toEqual({
      ok: false,
      errors: { name: "Nama wajib diisi." },
    });
  });

  it("rejects a name longer than 120 characters", () => {
    expect(validateRegisterForm("n".repeat(121), "user@example.com", "password123")).toEqual({
      ok: false,
      errors: { name: "Nama maksimal 120 karakter." },
    });
  });

  it("rejects an empty email", () => {
    expect(validateRegisterForm("RevoTask User", "  ", "password123")).toEqual({
      ok: false,
      errors: { email: "Email wajib diisi." },
    });
  });

  it("rejects an invalid email format", () => {
    expect(validateRegisterForm("RevoTask User", "not-an-email", "password123")).toEqual({
      ok: false,
      errors: { email: "Masukkan alamat email yang valid." },
    });
  });

  it("rejects an email longer than 255 characters", () => {
    const longEmail = `${"a".repeat(245)}@example.com`;
    expect(validateRegisterForm("RevoTask User", longEmail, "password123")).toEqual({
      ok: false,
      errors: { email: "Masukkan alamat email yang valid." },
    });
  });

  it("rejects an empty password", () => {
    expect(validateRegisterForm("RevoTask User", "user@example.com", "")).toEqual({
      ok: false,
      errors: { password: "Password wajib diisi." },
    });
  });

  it("returns errors for all missing fields", () => {
    expect(validateRegisterForm("", "", "")).toEqual({
      ok: false,
      errors: {
        name: "Nama wajib diisi.",
        email: "Email wajib diisi.",
        password: "Password wajib diisi.",
      },
    });
  });
});
