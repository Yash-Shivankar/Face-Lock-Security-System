import { useEffect, useState } from "react";
import { Notice } from "../components/Notice";
import { useGetOrganizationQuery, useUpdateOrganizationMutation } from "../services/api";
import type { Organization } from "../types";
import { errorText } from "../utils/errors";

export default function SettingsPage() {
  const { data: org } = useGetOrganizationQuery();
  const [save, { isLoading, isSuccess, error }] = useUpdateOrganizationMutation();
  const [mode, setMode] = useState<Organization["unlock_mode"]>("both");
  const [threshold, setThreshold] = useState(0.5);
  useEffect(() => { if (org) { setMode(org.unlock_mode); setThreshold(org.match_threshold); } }, [org]);
  if (!org) return <p>Loading…</p>;

  return (
    <section>
      <h2>Settings</h2>
      <label>Unlock mode
        <select value={mode} onChange={(e) => setMode(e.target.value as Organization["unlock_mode"])}>
          <option value="both">ID card + face (strongest, recommended)</option>
          <option value="face">Face only (medium trust)</option>
          <option value="card">ID card only (low trust)</option>
        </select>
      </label>
      <label>Face match threshold: {threshold.toFixed(2)}
        <input type="range" min={0.3} max={0.8} step={0.01} value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} />
      </label>
      <p className="muted">Higher = stricter: fewer wrong people let in, more genuine people asked to retry. Face-only mode automatically adds a further margin because it searches everyone.</p>
      <button disabled={isLoading} onClick={() => save({ unlock_mode: mode, match_threshold: threshold })}>Save</button>
      {isSuccess && <Notice kind="ok">Saved.</Notice>}
      {error && <Notice kind="error">{errorText(error)}</Notice>}
    </section>
  );
}
