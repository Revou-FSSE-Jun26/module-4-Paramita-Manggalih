"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { ApiError, apiRequest } from "@/lib/apiClient";
import type { SafeUser } from "@/lib/sessionServer";
import {
  validateProfileForm,
  type ProfileFieldErrors,
} from "@/lib/profileValidation";

export default function ProfilePage() {
  const router = useRouter();
  const {
    accessToken,
    user,
    isAuthenticated,
    isLoading,
    updateUser,
  } = useAuth();

  const [name, setName] = useState(user?.name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [fieldErrors, setFieldErrors] = useState<ProfileFieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthenticated, isLoading, router]);

  useEffect(() => {
    if (user) {
      setName(user.name);
      setEmail(user.email);
    }
  }, [user]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    setSuccessMessage(null);

    const validation = validateProfileForm(name, email);
    if (!validation.ok) {
      setFieldErrors(validation.errors);
      return;
    }

    if (!accessToken) {
      router.replace("/login");
      return;
    }

    setFieldErrors({});
    setIsSubmitting(true);

    try {
      const updatedProfile = await apiRequest<SafeUser>("/api/users/me", {
        method: "PATCH",
        accessToken,
        body: validation.values,
      });

      updateUser(updatedProfile);
      setName(updatedProfile.name);
      setEmail(updatedProfile.email);
      setSuccessMessage("Perubahan profil berhasil disimpan.");
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setFormError("Email tersebut sudah digunakan oleh akun lain.");
      } else if (error instanceof ApiError && error.status === 422) {
        setFormError("Data profil tidak valid. Periksa kembali nama dan email.");
      } else if (error instanceof ApiError && error.status === 401) {
        setFormError("Sesi kamu sudah berakhir. Silakan login kembali.");
      } else if (error instanceof Error) {
        setFormError(error.message);
      } else {
        setFormError("Profil belum berhasil diperbarui. Silakan coba lagi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isLoading) {
    return (
      <main className="profile-page">
        <section className="profile-card" aria-live="polite">
          <p className="profile-muted">Memeriksa sesi...</p>
        </section>
      </main>
    );
  }

  if (!isAuthenticated || !user) {
    return (
      <main className="profile-page">
        <section className="profile-card" aria-live="polite">
          <p className="profile-muted">Mengalihkan ke halaman login...</p>
        </section>
      </main>
    );
  }

  return (
    <main className="profile-page">
      <div className="profile-container">
        <header className="profile-topbar">
          <Link className="profile-back-link" href="/">
            Kembali ke workspace
          </Link>
          <span className="profile-topbar-label">REVOTASK ACCOUNT</span>
        </header>

        <section className="profile-card" aria-labelledby="profile-title">
          <div className="profile-heading">
            <div className="profile-avatar" aria-hidden="true">
              {user.name.charAt(0).toUpperCase()}
            </div>
            <div>
              <p className="profile-eyebrow">PENGATURAN AKUN</p>
              <h1 className="profile-title" id="profile-title">Profil Saya</h1>
              <p className="profile-description">
                Lihat dan perbarui informasi akun RevoTask kamu.
              </p>
            </div>
          </div>

          <div className="profile-divider" />

          <form className="profile-form" onSubmit={handleSubmit} noValidate>
            <div className="profile-field">
              <label className="profile-label" htmlFor="profile-name">Nama</label>
              <input
                className="profile-input"
                id="profile-name"
                name="name"
                type="text"
                autoComplete="name"
                maxLength={120}
                value={name}
                onChange={(event) => {
                  setName(event.target.value);
                  setFieldErrors((current) => ({ ...current, name: undefined }));
                  setFormError(null);
                  setSuccessMessage(null);
                }}
                aria-invalid={Boolean(fieldErrors.name)}
                aria-describedby={fieldErrors.name ? "profile-name-error" : undefined}
                disabled={isSubmitting}
              />
              {fieldErrors.name && (
                <p className="profile-field-error" id="profile-name-error">
                  {fieldErrors.name}
                </p>
              )}
            </div>

            <div className="profile-field">
              <label className="profile-label" htmlFor="profile-email">Email</label>
              <input
                className="profile-input"
                id="profile-email"
                name="email"
                type="email"
                inputMode="email"
                autoComplete="email"
                maxLength={255}
                value={email}
                onChange={(event) => {
                  setEmail(event.target.value);
                  setFieldErrors((current) => ({ ...current, email: undefined }));
                  setFormError(null);
                  setSuccessMessage(null);
                }}
                aria-invalid={Boolean(fieldErrors.email)}
                aria-describedby={fieldErrors.email ? "profile-email-error" : undefined}
                disabled={isSubmitting}
              />
              {fieldErrors.email && (
                <p className="profile-field-error" id="profile-email-error">
                  {fieldErrors.email}
                </p>
              )}
            </div>

            {formError && (
              <p className="profile-form-error" role="alert">{formError}</p>
            )}
            {successMessage && (
              <p className="profile-success" role="status">{successMessage}</p>
            )}

            <div className="profile-actions">
              <button className="profile-submit" type="submit" disabled={isSubmitting}>
                {isSubmitting ? "Menyimpan..." : "Simpan Perubahan"}
              </button>
            </div>
          </form>

          <p className="profile-note">
            Perubahan nama dan email akan disimpan pada akun kamu. Password tidak
            dapat diubah melalui halaman profil.
          </p>
        </section>
      </div>
    </main>
  );
}