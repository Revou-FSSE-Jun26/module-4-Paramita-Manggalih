"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ApiError, apiRequest } from "@/lib/apiClient";
import { useAuth } from "@/context/AuthContext";

type CreatedBoard = {
  id: number;
  name: string;
  description?: string | null;
};

export default function CreateBoardForm() {
  const router = useRouter();
  const { accessToken, isAuthenticated, isLoading } = useAuth();

  const [isOpen, setIsOpen] = useState(false);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    const trimmedName = name.trim();

    if (!trimmedName) {
      setError("Nama board wajib diisi.");
      return;
    }

    if (trimmedName.length > 255) {
      setError("Nama board maksimal 255 karakter.");
      return;
    }

    if (!accessToken || !isAuthenticated) {
      setError("Sesi login tidak tersedia. Silakan login kembali.");
      return;
    }

    setIsSubmitting(true);

    try {
      await apiRequest<CreatedBoard>("/api/boards", {
        method: "POST",
        accessToken,
        body: { name: trimmedName },
      });

      setName("");
      setIsOpen(false);
      router.refresh();
    } catch (requestError) {
      if (requestError instanceof ApiError) {
        if (requestError.status === 401) {
          setError("Sesi login telah berakhir. Silakan login kembali.");
        } else {
          setError(requestError.message);
        }
      } else {
        setError("Board belum berhasil dibuat. Periksa koneksi dan coba lagi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="dashboard-create">
      <button
        type="button"
        className="dashboard-primary-button"
        onClick={() => {
          setIsOpen((current) => !current);
          setError(null);
        }}
        aria-expanded={isOpen}
        aria-controls="create-board-form"
        disabled={isLoading || !isAuthenticated}
      >
        {isOpen ? "Batal" : "+ Buat Board"}
      </button>

      {isOpen && (
        <form
          id="create-board-form"
          className="dashboard-create-form"
          onSubmit={handleSubmit}
        >
          <label htmlFor="board-name" className="dashboard-label">
            Nama board
          </label>

          <input
            id="board-name"
            className="dashboard-input"
            type="text"
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              setError(null);
            }}
            placeholder="Contoh: Project RevoTask"
            maxLength={255}
            required
            disabled={isSubmitting}
            autoFocus
          />

          {error && (
            <p className="dashboard-error" role="alert">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="dashboard-primary-button"
            disabled={isSubmitting}
          >
            {isSubmitting ? "Membuat..." : "Simpan Board"}
          </button>
        </form>
      )}
    </section>
  );
}
