import { useRef, useState } from "react";
import { useCamera } from "../hooks/useCamera";
import type { Challenge, UnlockMode, UnlockPayload } from "../types";
import { captureFrame, sleep } from "../utils/camera";
import { CameraView } from "./CameraView";

const FRAME_COUNT = 12;
const FRAME_GAP_MS = 280;
const TURN_PROMPT_AT = 3;

interface Props {
  mode: UnlockMode;
  busy: boolean;
  getChallenge: () => Promise<Challenge>;
  onSubmit: (p: UnlockPayload) => Promise<void>;
  submitLabel?: string;
}

// One capture flow shared by the unlock station and the "Sign in with FaceLock" screen:
// optional ID-card capture, then a server-issued head-turn challenge recorded as a short frame burst.
export function UnlockCapture({ mode, busy, getChallenge, onSubmit, submitLabel }: Props) {
  const cam = useCamera();
  const [card, setCard] = useState<string | null>(null);
  const [overlay, setOverlay] = useState("");
  const [capturing, setCapturing] = useState(false);
  const [err, setErr] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const needCard = mode !== "face";
  const needFace = mode !== "card";

  function loadCardFile(f?: File) {
    if (!f) return;
    const r = new FileReader();
    r.onload = () => setCard(String(r.result));
    r.readAsDataURL(f);
  }

  async function run() {
    const video = cam.videoRef.current;
    setErr("");
    if (!needFace) { await onSubmit({ card_image: card ?? undefined }); return; }
    if (!video) return;
    setCapturing(true);
    try {
      const ch = await getChallenge();
      setOverlay("Look straight at the camera…");
      await sleep(900);
      const frames: string[] = [];
      for (let i = 0; i < FRAME_COUNT; i++) {
        if (i === TURN_PROMPT_AT) setOverlay(`Now slowly turn your head to your ${ch.direction.toUpperCase()}`);
        frames.push(captureFrame(video, 480, 0.8));
        await sleep(FRAME_GAP_MS);
      }
      setOverlay("Checking…");
      await onSubmit({ challenge_id: ch.challenge_id, frames, card_image: card ?? undefined });
    } catch {
      setErr("Could not start the check. Please try again.");
    } finally { setCapturing(false); setOverlay(""); }
  }

  const working = capturing || busy;
  const canRun = (cam.ready || !needFace) && !working && (!needCard || !!card);
  return (
    <div>
      <CameraView {...cam} onStart={cam.start} overlay={overlay} />
      {needCard && (
        <div className="row">
          <button className="ghost" disabled={!cam.ready || working} onClick={() => cam.videoRef.current && setCard(captureFrame(cam.videoRef.current, 1024, 0.92))}>1. Capture ID card from camera</button>
          <button className="ghost" disabled={working} onClick={() => fileRef.current?.click()}>or upload card image</button>
          <input ref={fileRef} type="file" accept="image/*" hidden onChange={(e) => loadCardFile(e.target.files?.[0])} />
          {card && <img className="thumb" src={card} alt="Captured ID card" />}
        </div>
      )}
      <button disabled={!canRun} onClick={run}>
        {working ? "Working…" : submitLabel ?? (needFace ? `${needCard ? "2. " : ""}Start face check` : "Verify card")}
      </button>
      {err && <div className="notice error">{err}</div>}
    </div>
  );
}
