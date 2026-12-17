import { useState } from "react";
import { useCamera } from "../hooks/useCamera";
import { useEnrollFacesMutation } from "../services/api";
import { captureFrame, sleep } from "../utils/camera";
import { errorText } from "../utils/errors";
import { CameraView } from "./CameraView";
import { Notice } from "./Notice";

const STEPS = ["Look straight at the camera", "Turn slightly to your left", "Turn slightly to your right"];

// Captures three photos (front, slightly left, slightly right); the server turns them into encrypted templates.
export function FaceEnroll({ memberId, onDone }: { memberId: number; onDone: () => void }) {
  const cam = useCamera();
  const [enroll, { isLoading, error }] = useEnrollFacesMutation();
  const [step, setStep] = useState("");
  const [capturing, setCapturing] = useState(false);

  async function run() {
    if (!cam.videoRef.current) return;
    setCapturing(true);
    const shots: string[] = [];
    for (const s of STEPS) {
      setStep(s);
      await sleep(2200);
      shots.push(captureFrame(cam.videoRef.current));
    }
    setStep("Processing…");
    setCapturing(false);
    const r = await enroll({ id: memberId, images: shots });
    setStep("");
    if ("data" in r) { cam.stop(); onDone(); }
  }

  const busy = capturing || isLoading;
  return (
    <div>
      <CameraView {...cam} onStart={cam.start} overlay={step} />
      <button disabled={!cam.ready || busy} onClick={run}>{busy ? "Capturing…" : "Start face enrolment"}</button>
      {error && <Notice kind="error">{errorText(error)}</Notice>}
    </div>
  );
}
