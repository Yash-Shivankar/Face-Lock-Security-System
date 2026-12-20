import { useState, type ChangeEvent, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Notice } from "../components/Notice";
import { useDebounced } from "../hooks/useDebounced";
import { useCreateMemberMutation, useImportMembersMutation, useListMembersQuery } from "../services/api";
import { useAppSelector } from "../store";
import { errorText } from "../utils/errors";

const EMPTY = { member_no: "", full_name: "", email: "", consent: false };

export default function MembersPage() {
  const admin = useAppSelector((s) => s.auth.user?.role === "admin");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const search = useDebounced(q);
  const { data, isFetching } = useListMembersQuery({ q: search, page });
  const [createMember, create] = useCreateMemberMutation();
  const [form, setForm] = useState(EMPTY);
  const [importMembers, imp] = useImportMembersMutation();
  const [importConsent, setImportConsent] = useState(false);
  const pages = data ? Math.max(1, Math.ceil(data.count / data.page_size)) : 1;

  async function add(e: FormEvent) {
    e.preventDefault();
    if ("data" in (await createMember(form))) setForm(EMPTY);
  }

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (file) await importMembers({ csv: await file.text(), consent: importConsent });
  }

  return (
    <section>
      <h2>Members {data && <small className="muted">({data.count})</small>}</h2>
      <input className="search" placeholder="Search by name or number" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
      <table className={isFetching ? "loading" : ""}>
        <thead><tr><th>No.</th><th>Name</th><th>Face</th><th></th></tr></thead>
        <tbody>
          {data?.results.map((m) => (
            <tr key={m.id}>
              <td>{m.member_no}</td><td>{m.full_name}</td>
              <td><span className={`pill ${m.enrolled ? "granted" : "denied"}`}>{m.enrolled ? "enrolled" : "not enrolled"}</span></td>
              <td><Link to={`/members/${m.id}`}>Open</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
      {data?.count === 0 && <p className="muted">No members found.</p>}
      {pages > 1 && (
        <div className="row">
          <button className="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button className="ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
      {admin && (
        <form className="inline-form" onSubmit={add}>
          <h3>Add a member</h3>
          <input placeholder="Member / roll number" value={form.member_no} onChange={(e) => setForm({ ...form, member_no: e.target.value })} required />
          <input placeholder="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          <input placeholder="Email (optional)" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <label className="check"><input type="checkbox" checked={form.consent} onChange={(e) => setForm({ ...form, consent: e.target.checked })} /> The member has agreed to face-data processing (required to enrol a face)</label>
          {create.error && <Notice kind="error">{errorText(create.error)}</Notice>}
          <button disabled={create.isLoading}>Add member</button>
        </form>
      )}
      {admin && (
        <div className="inline-form">
          <h3>Import members from CSV</h3>
          <p className="muted">Columns: <code>member_no, full_name, email</code> (email optional). Existing numbers are skipped, so re-uploading is safe.</p>
          <label className="check"><input type="checkbox" checked={importConsent} onChange={(e) => setImportConsent(e.target.checked)} /> These members have agreed to face-data processing</label>
          <input type="file" accept=".csv,text/csv" onChange={onFile} disabled={imp.isLoading} />
          {imp.error && <Notice kind="error">{errorText(imp.error)}</Notice>}
          {imp.data && (
            <Notice kind={imp.data.errors.length ? "error" : "ok"}>
              Imported {imp.data.created}, skipped {imp.data.skipped} existing
              {imp.data.errors.length > 0 && <>; {imp.data.errors.length} row(s) need fixing: {imp.data.errors.slice(0, 5).map((x) => `line ${x.line} (${x.error})`).join("; ")}</>}
            </Notice>
          )}
        </div>
      )}
    </section>
  );
}
