import { useState } from "react";
import { useParams } from "react-router-dom";
import { CameraView } from "../components/CameraView";
import { Notice } from "../components/Notice";
import { useCamera } from "../hooks/useCamera";
import { useGetEnrolLinkQuery, useSelfEnrollMutation } from "../services/api";
import { captureFrame, sleep } from "../utils/camera";
import { errorText } from "../utils/errors";

const STEPS = ["Look straight at the camera", "Turn slightly to your left", "Turn slightly to your right"];

// Public page opened from an admin's one-time link: the person agrees and enrols their own face.
export default function SelfEnrollPage() {
  const token = useParams().token ?? "";
  const { data: info, error: linkError, isLoading } = useGetEnrolLinkQuery(token);
  const [selfEnroll, enrol] = useSelfEnrollMutation();
  const cam = useCamera();
  const [consent, setConsent] = useState(false);
  const [step, setStep] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    if (!cam.videoRef.current) return;
    setBusy(true);
    const shots: string[] = [];
    for (const s of STEPS) {
      setStep(s);
      await sleep(2200);
      shots.push(captureFrame(cam.videoRef.current));
    }
    setStep("Processing…");
    const r = await selfEnroll({ token, consent, images: shots });
    setStep("");
    setBusy(false);
    if ("data" in r) cam.stop();
  }

  if (isLoading) return <p>Loading…</p>;
  if (linkError) return <main className="auth-card wide"><Notice kind="error">{errorText(linkError)}</Notice></main>;
  if (enrol.data) return <main className="auth-card wide"><Notice kind="ok">Thank you, {info?.full_name}. Your face is enrolled. No photos were stored; ask your administrator for your ID card.</Notice></main>;
  return (
    <main className="auth-card wide">
      <h2>Enrol your face</h2>
      <p>{info?.full_name} <small className="muted">#{info?.member_no} · {info?.organization}</small></p>
      <label className="check"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} /> I agree that {info?.organization} stores an encrypted face template to unlock access. I can ask for it to be deleted at any time.</label>
      <CameraView {...cam} onStart={cam.start} overlay={step} />
      <button disabled={!cam.ready || !consent || busy} onClick={run}>{busy ? "Capturing…" : "Start face enrolment"}</button>
      {enrol.error && <Notice kind="error">{errorText(enrol.error)}</Notice>}
    </main>
  );
}
