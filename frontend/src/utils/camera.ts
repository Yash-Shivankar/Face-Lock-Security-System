// Capture helpers: turn the live <video> into JPEG data URLs the API accepts.
export function captureFrame(video: HTMLVideoElement, maxWidth = 640, quality = 0.85): string {
  const scale = Math.min(1, maxWidth / (video.videoWidth || maxWidth));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round((video.videoWidth || 640) * scale);
  canvas.height = Math.round((video.videoHeight || 480) * scale);
  canvas.getContext("2d")!.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", quality);
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
