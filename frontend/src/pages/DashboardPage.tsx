import { Link } from "react-router-dom";
import { useGetOrganizationQuery, useListEventsQuery } from "../services/api";
import { useAppSelector } from "../store";
import { fmtDate, reasonText } from "../utils/format";

export default function DashboardPage() {
  const user = useAppSelector((s) => s.auth.user);
  const { data: org } = useGetOrganizationQuery();
  const { data } = useListEventsQuery(undefined, { pollingInterval: 15000 });
  const summary = data?.summary ?? { granted: 0, denied: 0, members: 0 };
  const events = data?.events.slice(0, 8) ?? [];
  const personal = user?.account_type === "personal";

  return (
    <section>
      <h2>Welcome, {user?.username}</h2>
      <div className="grid">
        <div className="stat"><span>{summary.granted}</span>Unlocked (24h)</div>
        <div className="stat"><span>{summary.denied}</span>Denied (24h)</div>
        <div className="stat"><span>{summary.members}</span>{personal ? "Person" : "Members"}</div>
        <div className="stat"><span className="small">{org?.unlock_mode === "both" ? "Face + card" : org?.unlock_mode}</span>Unlock mode</div>
      </div>
      <div className="row">
        <Link className="btn" to="/scan">Open unlock station</Link>
        {personal ? <Link className="btn ghost" to="/me">Manage my face & card</Link> : <Link className="btn ghost" to="/members">Manage members</Link>}
      </div>
      <h3>Recent activity</h3>
      {events.length === 0 ? <p className="muted">Nothing yet.</p> : (
        <table>
          <thead><tr><th>When</th><th>Who</th><th>Method</th><th>Result</th><th>Trust</th></tr></thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id}>
                <td>{fmtDate(e.created_at)}</td><td>{e.member ?? "—"}</td><td>{e.method}</td>
                <td><span className={`pill ${e.result}`}>{e.result}</span>{e.result === "denied" && <small> {reasonText(e.reason)}</small>}</td>
                <td>{e.trust}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
