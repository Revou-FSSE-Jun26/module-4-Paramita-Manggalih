import { describe, expect, it } from "vitest";
import { validateProfileForm } from "../lib/profileValidation";

describe("validateProfileForm", () => {
  it("accepts valid name and email and trims surrounding whitespace", () => {
    expect(validateProfileForm("  Ada Lovelace  ", " ada@example.com ")).toEqual({
      ok: true,
      values: {
        name: "Ada Lovelace",
        email: "ada@example.com",
      },
    });
  });

  it("rejects an empty name", () => {
    expect(validateProfileForm("", "ada@example.com")).toMatchObject({
      ok: false,
      errors: { name: "Nama wajib diisi." },
    });
  });

  it("rejects a whitespace-only name", () => {
    const result = validateProfileForm("   ", "ada@example.com");
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.errors.name).toBe("Nama wajib diisi.");
  });

  it("rejects a name longer than 120 characters", () => {
    const result = validateProfileForm("a".repeat(121), "ada@example.com");
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.errors.name).toBe("Nama maksimal 120 karakter.");
  });

  it("accepts a name exactly 120 characters long", () => {
    expect(validateProfileForm("a".repeat(120), "ada@example.com").ok).toBe(true);
  });

  it("rejects an empty email", () => {
    const result = validateProfileForm("Ada", "");
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.errors.email).toBe("Email wajib diisi.");
  });

  it("rejects an invalid email address", () => {
    const result = validateProfileForm("Ada", "not-an-email");
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.errors.email).toBe("Masukkan alamat email yang valid.");
    }
  });

  it("rejects an email longer than 255 characters", () => {
    const result = validateProfileForm("Ada", `${"a".repeat(244)}@example.com`);
    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.errors.email).toBe("Email maksimal 255 karakter.");
    }
  });
});