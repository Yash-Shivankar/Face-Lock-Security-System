import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Notice } from "../components/Notice";
import { useRegisterOrganizationMutation, useRegisterPersonalMutation } from "../services/api";
import { errorText } from "../utils/errors";

export default function RegisterPage() {
  const nav = useNavigate();
  const [kind, setKind] = useState<"personal" | "organization">("personal");
  const [f, setF] = useState({ username: "", password: "", email: "", name: "", consent: false });
  const [regPersonal, p] = useRegisterPersonalMutation();
  const [regOrg, o] = useRegisterOrganizationMutation();
  const set = (k: keyof typeof f, v: string | boolean) => setF((s) => ({ ...s, [k]: v }));
  const busy = p.isLoading || o.isLoading;
  const error = kind === "personal" ? p.error : o.error;

  async function submit(e: FormEvent) {
    e.preventDefault();
    const base = { username: f.username, password: f.password, email: f.email, consent: f.consent };
    const r = kind === "personal"
      ? await regPersonal({ ...base, full_name: f.name })
      : await regOrg({ ...base, organization_name: f.name });
    if ("data" in r) nav(kind === "personal" ? "/me" : "/members");
  }

  return (
    <div className="auth-card wide">
      <h1>Create your FaceLock account</h1>
      <div className="tabs">
        <button type="button" className={kind === "personal" ? "tab on" : "tab"} onClick={() => setKind("personal")}>Personal</button>
        <button type="button" className={kind === "organization" ? "tab on" : "tab"} onClick={() => setKind("organization")}>Organization</button>
      </div>
      <p className="muted">
        {kind === "personal"
          ? "Just you: enrol your own face, get a personal ID card, and protect your own apps."
          : "A company, college or clinic: register, add members, and issue each of them an organization ID card."}
      </p>
      <form onSubmit={submit}>
        <label>{kind === "personal" ? "Your full name" : "Organization name"}
          <input value={f.name} onChange={(e) => set("name", e.target.value)} required />
        </label>
        <label>Email<input type="email" value={f.email} onChange={(e) => set("email", e.target.value)} required /></label>
        <label>Username<input value={f.username} onChange={(e) => set("username", e.target.value)} autoComplete="username" required /></label>
        <label>Password (10+ characters)
          <input type="password" value={f.password} onChange={(e) => set("password", e.target.value)} autoComplete="new-password" minLength={10} required />
        </label>
        <label className="check">
          <input type="checkbox" checked={f.consent} onChange={(e) => set("consent", e.target.checked)} />
          I agree that FaceLock may process face data to verify identity. Face templates are stored encrypted, no photos are kept, and I can delete them at any time.
        </label>
        {error && <Notice kind="error">{errorText(error)}</Notice>}
        <button disabled={busy || !f.consent}>{busy ? "Creating…" : "Create account"}</button>
      </form>
      <p className="muted">Already registered? <Link to="/login">Sign in</Link></p>
    </div>
  );
}
