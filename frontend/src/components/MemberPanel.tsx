import { useState } from "react";
import { useAppSelector } from "../store";
import { useCreateEnrolLinkMutation, useDeleteBiometricsMutation, useGetCardBackMutation, useGetCardDesignQuery, useGetMemberQuery, useIssueCardMutation, useRevokeCardsMutation } from "../services/api";
import { errorText } from "../utils/errors";
import { FaceEnroll } from "./FaceEnroll";
import { Notice } from "./Notice";

// Enrol a face, issue/revoke the ID card, delete biometrics. Shared by organization members and personal accounts.
export function MemberPanel({ memberId }: { memberId: number }) {
  const { data: member, isLoading } = useGetMemberQuery(memberId);
  const [issueCard, issue] = useIssueCardMutation();
  const [revokeCards, revoke] = useRevokeCardsMutation();
  const [deleteBio, del] = useDeleteBiometricsMutation();
  const admin = useAppSelector((s) => s.auth.user?.role === "admin");
  const [createLink, link] = useCreateEnrolLinkMutation();
  const [linkUrl, setLinkUrl] = useState("");
  const [enrolling, setEnrolling] = useState(false);
  const [okMsg, setOkMsg] = useState("");
  const [card, setCard] = useState<string | null>(null);
  const [back, setBack] = useState<string | null>(null);
  const { data: design } = useGetCardDesignQuery(undefined, { skip: !admin });
  const [getBack] = useGetCardBackMutation();
  const error = issue.error ?? revoke.error ?? del.error ?? link.error;

  if (isLoading || !member) return <p>Loading…</p>;
  return (
    <div className="panel">
      <h3>{member.full_name} <small className="muted">#{member.member_no}</small></h3>
      <p>Face: <span className={`pill ${member.enrolled ? "granted" : "denied"}`}>{member.enrolled ? "enrolled" : "not enrolled"}</span>{" "}
        Consent: <span className={`pill ${member.consent_at ? "granted" : "denied"}`}>{member.consent_at ? "given" : "missing"}</span></p>
      <div className="row">
        <button onClick={() => setEnrolling((v) => !v)}>{enrolling ? "Close camera" : member.enrolled ? "Re-enrol face" : "Enrol face"}</button>
        {admin && !member.enrolled && (
          <button className="ghost" disabled={link.isLoading} onClick={async () => {
            const r = await createLink(member.id);
            if ("data" in r && r.data) setLinkUrl(`${window.location.origin}${r.data.path}`);
          }}>Create self-enrolment link</button>
        )}
        <button className="ghost" disabled={!member.enrolled || issue.isLoading} onClick={async () => {
          const r = await issueCard(member.id);
          if ("data" in r && r.data) {
            setCard(r.data);
            setOkMsg("New ID card issued. Any previous card was revoked.");
            const b = design?.show_back ? await getBack() : null;
            setBack(b && "data" in b && b.data ? b.data : null);
          }
        }}>Issue ID card</button>
        <button className="ghost" disabled={revoke.isLoading} onClick={async () => {
          const r = await revokeCards(member.id);
          if ("data" in r && r.data) { setCard(null); setBack(null); setOkMsg(`${r.data.revoked} card(s) revoked.`); }
        }}>Revoke cards</button>
        <button className="danger" disabled={!member.enrolled || del.isLoading} onClick={async () => {
          if (!confirm("Delete this person's stored face data?")) return;
          if ("data" in (await deleteBio(member.id))) setOkMsg("Face data deleted.");
        }}>Delete face data</button>
      </div>
      {error && <Notice kind="error">{errorText(error)}</Notice>}
      {okMsg && !error && <Notice kind="ok">{okMsg}</Notice>}
      {linkUrl && (
        <Notice kind="info">
          Send this one-time link to {member.full_name} (valid 7 days). They enrol on their own device:
          <br /><input readOnly value={linkUrl} onFocus={(e) => e.target.select()} style={{ width: "100%" }} />
        </Notice>
      )}
      {enrolling && <FaceEnroll memberId={member.id} onDone={() => { setEnrolling(false); setOkMsg("Face enrolled. No photos were stored."); }} />}
      {card && (
        <div>
          <img className="card-img" src={card} alt="ID card" />
          <a className="btn" href={card} download={`facelock-card-${member.member_no}.png`}>Download card</a>
          {back && (
            <>
              <img className="card-img" src={back} alt="ID card back" />
              <a className="btn" href={back} download={`facelock-card-${member.member_no}-back.png`}>Download back</a>
            </>
          )}
        </div>
      )}
    </div>
  );
}
