import { useEffect, type RefObject } from "react";

interface Props {
  videoRef: RefObject<HTMLVideoElement | null>;
  ready: boolean;
  error: string | null;
  onStart: () => void;
  overlay?: string;
}

// The preview is mirrored like a mirror (natural to follow); captured frames are NOT mirrored.
export function CameraView({ videoRef, ready, error, onStart, overlay }: Props) {
  useEffect(() => { onStart(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, []);
  return (
    <div className="camera">
      <video ref={videoRef} muted playsInline className="camera-video" />
      {!ready && !error && <div className="camera-msg">Starting camera…</div>}
      {error && <div className="camera-msg error">{error}</div>}
      {overlay && <div className="camera-overlay">{overlay}</div>}
    </div>
  );
}
