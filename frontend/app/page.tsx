import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import LogoutButton from "@/components/auth/LogoutButton";
import CreateBoardForm from "@/components/boards/CreateBoardForm";
import { ApiError } from "@/lib/apiClient";
import { serverApiRequest } from "@/lib/serverApiClient";
import { SESSION_COOKIE_NAME } from "@/lib/sessionServer";

type Board = {
  id: number;
  name: string;
};

export default async function HomePage() {
  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE_NAME)?.value;

  if (!token) {
    redirect("/login");
  }

  let boards: Board[] = [];
  let loadError: string | null = null;

  try {
    boards = await serverApiRequest<Board[]>("/api/boards");
  } catch (error) {
    if (error instanceof ApiError && [401, 422].includes(error.status)) {
      redirect("/login");
    }

    loadError = "Daftar board belum dapat dimuat. Silakan coba muat ulang halaman.";
  }

  return (
    <main className="dashboard-page">
      <div className="dashboard-container">
        <header className="dashboard-header">
          <Link href="/" className="dashboard-brand">
            <span className="dashboard-brand-mark" aria-hidden="true">R</span>
            <span>RevoTask</span>
          </Link>

          <nav className="dashboard-nav" aria-label="Navigasi utama">
            <Link href="/profile" className="dashboard-nav-link">
              Profil
            </Link>
            <LogoutButton />
          </nav>
        </header>

        <section className="dashboard-intro">
          <p className="dashboard-eyebrow">WORKSPACE</p>
          <h1>Dashboard</h1>
          <p className="dashboard-description">
            Kelola pekerjaan dan kolaborasi tim melalui board yang dapat kamu akses.
          </p>
        </section>

        <section className="dashboard-board-section" aria-labelledby="boards-heading">
          <div className="dashboard-section-header">
            <div>
              <h2 id="boards-heading">Board Saya</h2>
              <p className="dashboard-section-description">
                Daftar board yang tersedia untuk akun kamu.
              </p>
            </div>

            <CreateBoardForm />
          </div>

          {loadError ? (
            <div className="dashboard-empty-state" role="alert">
              <p className="dashboard-empty-title">Terjadi kesalahan</p>
              <p>{loadError}</p>
            </div>
          ) : boards.length === 0 ? (
            <div className="dashboard-empty-state">
              <div className="dashboard-empty-icon" aria-hidden="true">+</div>
              <h3 className="dashboard-empty-title">Belum ada board</h3>
              <p>
                Kamu belum memiliki board yang dapat diakses.
                Buat board pertama untuk mulai mengelola pekerjaan.
              </p>
            </div>
          ) : (
            <div className="dashboard-board-grid">
              {boards.map((board) => (
                <Link
                  key={board.id}
                  href={`/boards/${board.id}`}
                  className="dashboard-board-card"
                >
                  <span className="dashboard-board-icon" aria-hidden="true">
                    B
                  </span>
                  <span className="dashboard-board-name">{board.name}</span>
                  <span className="dashboard-board-action">
                    Buka board →
                  </span>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
