"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";

export default function RequireAuth({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthenticated, isLoading, router]);

  if (isLoading) {
    return (
      <main aria-live="polite" aria-busy="true">
        <p>Memeriksa sesi...</p>
      </main>
    );
  }

  if (!isAuthenticated) {
    return (
      <main aria-live="polite">
        <p>Mengarahkan ke halaman login...</p>
      </main>
    );
  }

  return <>{children}</>;
}