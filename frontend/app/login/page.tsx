"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ApiError, apiRequest } from "@/lib/apiClient";
import { useAuth } from "@/context/AuthContext";
import { validateLoginForm, type LoginFieldErrors } from "@/lib/loginValidation";

type LoginResponse = {
  access_token?: unknown;
};

export default function LoginPage() {
  const router = useRouter();
  const { establishSession, isAuthenticated, isLoading } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<LoginFieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.replace("/");
      router.refresh();
    }
  }, [isAuthenticated, isLoading, router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);

    const validation = validateLoginForm(email, password);
    if (!validation.ok) {
      setFieldErrors(validation.errors);
      return;
    }

    setFieldErrors({});
    setIsSubmitting(true);

    try {
      const response = await apiRequest<LoginResponse>("/api/auth/login", {
        method: "POST",
        body: validation.values,
      });

      if (typeof response.access_token !== "string" || response.access_token.trim().length === 0) {
        throw new Error("Server tidak mengembalikan access token yang valid.");
      }

      // AuthContext keeps the primary JWT in memory and asks the Next.js
      // Route Handler to validate it and create the HttpOnly SSR mirror.
      await establishSession(response.access_token);
      router.replace("/");
      router.refresh();
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setFormError("Email atau password tidak sesuai.");
      } else if (error instanceof ApiError && error.status === 422) {
        setFormError("Periksa kembali format email dan password.");
      } else {
        setFormError("Login belum berhasil. Periksa koneksi dan coba lagi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isLoading) {
    return (
      <main className="auth-page">
        <section className="auth-card" aria-live="polite">
          <p className="auth-muted">Memeriksa sesi...</p>
        </section>
      </main>
    );
  }

  if (isAuthenticated) {
    return (
      <main className="auth-page">
        <section className="auth-card" aria-live="polite">
          <p className="auth-muted">Mengalihkan ke beranda...</p>
        </section>
      </main>
    );
  }

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="login-title">
        <div className="auth-brand-mark" aria-hidden="true">R</div>
        <p className="auth-eyebrow">REVOTASK WORKSPACE</p>
        <h1 className="auth-title" id="login-title">Selamat datang kembali</h1>
        <p className="auth-description">Masuk untuk melanjutkan pekerjaan dan kolaborasi tim kamu.</p>

        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <div className="auth-field">
            <label className="auth-label" htmlFor="login-email">Email</label>
            <input
              className="auth-input"
              id="login-email"
              name="email"
              type="email"
              inputMode="email"
              autoComplete="email"
              placeholder="nama@contoh.com"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setFieldErrors((current) => ({ ...current, email: undefined }));
                setFormError(null);
              }}
              aria-invalid={Boolean(fieldErrors.email)}
              aria-describedby={fieldErrors.email ? "login-email-error" : undefined}
              disabled={isSubmitting}
            />
            {fieldErrors.email && (
              <p className="auth-field-error" id="login-email-error">{fieldErrors.email}</p>
            )}
          </div>

          <div className="auth-field">
            <label className="auth-label" htmlFor="login-password">Password</label>
            <input
              className="auth-input"
              id="login-password"
              name="password"
              type="password"
              autoComplete="current-password"
              placeholder="Masukkan password"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                setFieldErrors((current) => ({ ...current, password: undefined }));
                setFormError(null);
              }}
              aria-invalid={Boolean(fieldErrors.password)}
              aria-describedby={fieldErrors.password ? "login-password-error" : undefined}
              disabled={isSubmitting}
            />
            {fieldErrors.password && (
              <p className="auth-field-error" id="login-password-error">{fieldErrors.password}</p>
            )}
          </div>

          {formError && (
            <p className="auth-form-error" role="alert">{formError}</p>
          )}

          <button className="auth-submit" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Memproses..." : "Masuk"}
          </button>
        </form>

        <p className="auth-footer">Gunakan akun RevoTask yang sudah terdaftar.</p>
      </section>
    </main>
  );
}