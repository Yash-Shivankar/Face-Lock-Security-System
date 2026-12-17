import { useState, type FormEvent } from "react";
import { Notice } from "../components/Notice";
import {
  useCreateApplicationMutation, useDeleteApplicationMutation, useListApplicationsQuery,
  useRotateSecretMutation, useUpdateApplicationMutation,
} from "../services/api";
import type { Application } from "../types";
import { errorText } from "../utils/errors";

const ISSUER = `${window.location.protocol}//${window.location.hostname}:8000`;
const EMPTY = { name: "", redirect: "", is_confidential: true, unlock_mode: "inherit" as Application["unlock_mode"], min_trust: "medium" as Application["min_trust"] };

// Register any application that should use FaceLock as its security gate.
export default function ApplicationsPage() {
  const { data: apps = [] } = useListApplicationsQuery();
  const [create, c] = useCreateApplicationMutation();
  const [update] = useUpdateApplicationMutation();
  const [remove] = useDeleteApplicationMutation();
  const [rotate] = useRotateSecretMutation();
  const [form, setForm] = useState(EMPTY);
  const [secret, setSecret] = useState<{ name: string; client_id: string; secret: string | null } | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const r = await create({
      name: form.name, redirect_uris: form.redirect.split(/\s+/).filter(Boolean),
      is_confidential: form.is_confidential, unlock_mode: form.unlock_mode, min_trust: form.min_trust,
    });
    if ("data" in r && r.data) {
      setSecret({ name: r.data.name, client_id: r.data.client_id, secret: r.data.client_secret ?? null });
      setForm(EMPTY);
    }
  }

  return (
    <section>
      <h2>Applications</h2>
      <p className="muted">Any app can use FaceLock as its login or as a check before sensitive actions, using standard OpenID Connect.
        Discovery URL: <code>{ISSUER}/.well-known/openid-configuration</code></p>

      {secret && (
        <Notice kind="info">
          <strong>{secret.name}</strong> registered. Client ID: <code>{secret.client_id}</code>
          {secret.secret ? <> · Client secret (shown only now, store it in the app's server config): <code>{secret.secret}</code></> : <> · Public app: use PKCE, no secret.</>}
          <button className="ghost small" onClick={() => setSecret(null)}>Done</button>
        </Notice>
      )}

      <table>
        <thead><tr><th>Name</th><th>Client ID</th><th>Unlock</th><th>Min trust</th><th>Active</th><th></th></tr></thead>
        <tbody>
          {apps.map((a) => (
            <tr key={a.id}>
              <td>{a.name}<br /><small className="muted">{a.redirect_uris.join(", ")}</small></td>
              <td><code>{a.client_id}</code></td>
              <td>{a.unlock_mode}</td>
              <td>{a.min_trust}</td>
              <td><input type="checkbox" checked={a.is_active} onChange={(e) => update({ id: a.id, is_active: e.target.checked })} /></td>
              <td className="row">
                {a.is_confidential && <button className="ghost small" onClick={async () => {
                  const r = await rotate(a.id);
                  if ("data" in r && r.data) setSecret({ name: a.name, client_id: a.client_id, secret: r.data.client_secret });
                }}>New secret</button>}
                <button className="danger small" onClick={() => confirm(`Remove ${a.name}? Its users can no longer sign in.`) && remove(a.id)}>Remove</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {apps.length === 0 && <p className="muted">No applications yet.</p>}

      <form className="inline-form" onSubmit={submit}>
        <h3>Register an application</h3>
        <input placeholder="Application name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        <input placeholder="Redirect URL(s), space separated, e.g. https://myapp.com/auth/callback" value={form.redirect}
          onChange={(e) => setForm({ ...form, redirect: e.target.value })} required />
        <label>Type
          <select value={String(form.is_confidential)} onChange={(e) => setForm({ ...form, is_confidential: e.target.value === "true" })}>
            <option value="true">Server-side app (has a client secret)</option>
            <option value="false">Browser / mobile app (PKCE, no secret)</option>
          </select>
        </label>
        <label>Unlock method
          <select value={form.unlock_mode} onChange={(e) => setForm({ ...form, unlock_mode: e.target.value as Application["unlock_mode"] })}>
            <option value="inherit">Same as organization</option>
            <option value="both">ID card + face</option>
            <option value="face">Face only</option>
            <option value="card">ID card only</option>
          </select>
        </label>
        <label>Minimum trust
          <select value={form.min_trust} onChange={(e) => setForm({ ...form, min_trust: e.target.value as Application["min_trust"] })}>
            <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option>
          </select>
        </label>
        {c.error && <Notice kind="error">{errorText(c.error)}</Notice>}
        <button disabled={c.isLoading}>Register application</button>
      </form>
    </section>
  );
}
