import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Notice } from "../components/Notice";
import { useLoginMutation } from "../services/api";
import { useAppSelector } from "../store";

export default function LoginPage() {
  const access = useAppSelector((s) => s.auth.access);
  const nav = useNavigate();
  const [login, { isLoading, isError }] = useLoginMutation();
  const [u, setU] = useState("");
  const [p, setP] = useState("");
  if (access) return <Navigate to="/" replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    if ("data" in (await login({ username: u, password: p }))) nav("/");
  }

  return (
    <div className="auth-card">
      <h1>FaceLock</h1>
      <p className="muted">Unlock security with your face and ID card.</p>
      <form onSubmit={submit}>
        <label>Username<input value={u} onChange={(e) => setU(e.target.value)} autoComplete="username" required /></label>
        <label>Password<input type="password" value={p} onChange={(e) => setP(e.target.value)} autoComplete="current-password" required /></label>
        {isError && <Notice kind="error">Wrong username or password</Notice>}
        <button disabled={isLoading}>{isLoading ? "Signing in…" : "Sign in"}</button>
      </form>
      <p className="muted">New here? <Link to="/register">Create an account</Link></p>
    </div>
  );
}
