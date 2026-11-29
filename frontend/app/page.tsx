import RequireAuth from "@/components/auth/RequireAuth";
import LogoutButton from "@/components/auth/LogoutButton";

export default function HomePage() {
  return (
    <RequireAuth>
      <main>
        <header>
          <h1>RevoTask</h1>
          <LogoutButton />
        </header>
        <p>Frontend foundation is ready.</p>
      </main>
    </RequireAuth>
  );
}