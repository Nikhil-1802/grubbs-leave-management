"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getUser, User } from "./lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (getUser()) router.replace("/dashboard");
  }, [router]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const data = await api<{ access: string; refresh: string; user: User }>("/auth/login/", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      window.localStorage.setItem("leave_access", data.access);
      window.localStorage.setItem("leave_refresh", data.refresh);
      window.localStorage.setItem("leave_user", JSON.stringify(data.user));
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-card" aria-labelledby="login-title">
        <div className="brand-mark" aria-hidden="true">G</div>
        <p className="eyebrow">Grubbs Co.</p>
        <h1 id="login-title">Leave management</h1>
        <p className="muted">Sign in to request or review time off.</p>

        <form onSubmit={submit} noValidate>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />

          {error && <div className="alert error" role="alert">{error}</div>}

          <button className="button primary wide" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="demo-logins">
          <strong>Demo accounts</strong>
          <span>Employee: alex / Demo!Employee123</span>
          <span>Manager: manager / Demo!Manager123</span>
        </div>
      </section>
    </main>
  );
}
