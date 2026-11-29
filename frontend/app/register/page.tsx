"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ApiError, apiRequest } from "@/lib/apiClient";
import { validateRegisterForm, type RegisterFieldErrors } from "@/lib/registerValidation";

type RegisterResponse = {
  id: number;
  name: string;
  email: string;
};

export default function RegisterPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<RegisterFieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [registeredEmail, setRegisteredEmail] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    setRegisteredEmail(null);

    const validation = validateRegisterForm(name, email, password);
    if (!validation.ok) {
      setFieldErrors(validation.errors);
      return;
    }

    setFieldErrors({});
    setIsSubmitting(true);

    try {
      const user = await apiRequest<RegisterResponse>("/api/auth/register", {
        method: "POST",
        body: validation.values,
      });

      if (
        typeof user.id !== "number" ||
        typeof user.name !== "string" ||
        typeof user.email !== "string"
      ) {
        throw new Error("Server returned an invalid registration response");
      }

      setRegisteredEmail(user.email);
      setName("");
      setEmail("");
      setPassword("");
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setFormError("Email sudah terdaftar. Gunakan email lain atau masuk ke akun kamu.");
      } else if (error instanceof ApiError && error.status === 422) {
        setFormError(error.message || "Data registrasi tidak valid. Periksa kembali isian kamu.");
      } else {
        setFormError("Registrasi belum berhasil. Periksa koneksi dan coba lagi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="register-title">
        <div className="auth-brand-mark" aria-hidden="true">R</div>
        <p className="auth-eyebrow">REVOTASK WORKSPACE</p>
        <h1 className="auth-title" id="register-title">Buat akun RevoTask</h1>
        <p className="auth-description">Daftar untuk mulai mengatur pekerjaan dan berkolaborasi dengan tim kamu.</p>

        {registeredEmail ? (
          <div className="auth-success" role="status" aria-live="polite">
            <p className="auth-success-title">Registrasi berhasil!</p>
            <p>Akun untuk <strong>{registeredEmail}</strong> sudah dibuat. Silakan masuk untuk melanjutkan.</p>
            <Link className="auth-link auth-success-link" href="/login">Masuk sekarang</Link>
          </div>
        ) : (
          <form className="auth-form" onSubmit={handleSubmit} noValidate>
            <div className="auth-field">
              <label className="auth-label" htmlFor="register-name">Nama</label>
              <input
                className="auth-input"
                id="register-name"
                name="name"
                type="text"
                autoComplete="name"
                maxLength={120}
                placeholder="Nama lengkap"
                value={name}
                onChange={(event) => {
                  setName(event.target.value);
                  setFieldErrors((current) => ({ ...current, name: undefined }));
                  setFormError(null);
                }}
                aria-invalid={Boolean(fieldErrors.name)}
                aria-describedby={fieldErrors.name ? "register-name-error" : undefined}
                disabled={isSubmitting}
              />
              {fieldErrors.name && <p className="auth-field-error" id="register-name-error">{fieldErrors.name}</p>}
            </div>

            <div className="auth-field">
              <label className="auth-label" htmlFor="register-email">Email</label>
              <input
                className="auth-input"
                id="register-email"
                name="email"
                type="email"
                inputMode="email"
                autoComplete="email"
                maxLength={255}
                placeholder="nama@contoh.com"
                value={email}
                onChange={(event) => {
                  setEmail(event.target.value);
                  setFieldErrors((current) => ({ ...current, email: undefined }));
                  setFormError(null);
                }}
                aria-invalid={Boolean(fieldErrors.email)}
                aria-describedby={fieldErrors.email ? "register-email-error" : undefined}
                disabled={isSubmitting}
              />
              {fieldErrors.email && <p className="auth-field-error" id="register-email-error">{fieldErrors.email}</p>}
            </div>

            <div className="auth-field">
              <label className="auth-label" htmlFor="register-password">Password</label>
              <input
                className="auth-input"
                id="register-password"
                name="password"
                type="password"
                autoComplete="new-password"
                placeholder="Buat password"
                value={password}
                onChange={(event) => {
                  setPassword(event.target.value);
                  setFieldErrors((current) => ({ ...current, password: undefined }));
                  setFormError(null);
                }}
                aria-invalid={Boolean(fieldErrors.password)}
                aria-describedby={fieldErrors.password ? "register-password-error" : undefined}
                disabled={isSubmitting}
              />
              {fieldErrors.password && <p className="auth-field-error" id="register-password-error">{fieldErrors.password}</p>}
            </div>

            {formError && <p className="auth-form-error" role="alert">{formError}</p>}

            <button className="auth-submit" type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Mendaftarkan..." : "Daftar"}
            </button>
          </form>
        )}

        <p className="auth-footer">
          Sudah punya akun? <Link className="auth-link" href="/login">Masuk</Link>
        </p>
      </section>
    </main>
  );
}
