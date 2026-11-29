"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";

export default function LogoutButton() {
  const { logout } = useAuth();
  const router = useRouter();
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  async function handleLogout() {
    if (isLoggingOut) return;

    setIsLoggingOut(true);
    try {
      await logout();
      router.replace("/login");
      router.refresh();
    } catch {
      // Client auth state is cleared in AuthContext's finally block, but the
      // server cookie may remain when the request fails.
      window.alert("Logout belum terkonfirmasi oleh server. Status lokal sudah dibersihkan, tetapi cookie sesi mungkin masih berlaku. Periksa koneksi, lalu pastikan GET /api/session mengembalikan 401 sebelum menganggap logout selesai.");
      router.replace("/login");
      router.refresh();
    } finally {
      setIsLoggingOut(false);
    }
  }

  return (
    <button type="button" onClick={handleLogout} disabled={isLoggingOut}>
      {isLoggingOut ? "Keluar..." : "Logout"}
    </button>
  );
}