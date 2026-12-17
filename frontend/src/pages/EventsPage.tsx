import { useState } from "react";
import { useListAuditQuery, useListEventsQuery } from "../services/api";
import { fmtDate, reasonText } from "../utils/format";

export default function EventsPage() {
  const [filter, setFilter] = useState("");
  const { data } = useListEventsQuery(filter || undefined);
  const { data: audit = [] } = useListAuditQuery();
  return (
    <section>
      <h2>Access activity</h2>
      <select value={filter} onChange={(e) => setFilter(e.target.value)}>
        <option value="">All</option><option value="granted">Granted</option><option value="denied">Denied</option>
      </select>
      <table>
        <thead><tr><th>When</th><th>Who</th><th>Method</th><th>Result</th><th>Score</th><th>Trust</th></tr></thead>
        <tbody>
          {data?.events.map((e) => (
            <tr key={e.id}>
              <td>{fmtDate(e.created_at)}</td><td>{e.member ?? "—"}</td><td>{e.method}</td>
              <td><span className={`pill ${e.result}`}>{e.result}</span>{e.reason && <small> {reasonText(e.reason)}</small>}</td>
              <td>{e.score ?? "—"}</td><td>{e.trust}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Audit log</h3>
      <table>
        <thead><tr><th>When</th><th>Actor</th><th>Action</th></tr></thead>
        <tbody>{audit.map((a) => <tr key={a.id}><td>{fmtDate(a.created_at)}</td><td>{a.actor ?? "system"}</td><td>{a.action}</td></tr>)}</tbody>
      </table>
    </section>
  );
}
