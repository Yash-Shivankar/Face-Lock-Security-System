export const fmtDate = (iso: string) => new Date(iso).toLocaleString();

const REASONS: Record<string, string> = {
  card_invalid: "ID card not recognised, expired or revoked",
  liveness_failed: "Liveness check failed: follow the head-turn instruction",
  spoof_suspected: "The camera image looks like a screen or print. Use the live camera, not a photo.",
  face_not_single: "Exactly one face must be visible",
  face_mismatch: "Face does not match the ID card",
  face_unknown: "Face not recognised",
  face_changed: "Face changed during the check",
  poor_quality: "Image quality too low: improve lighting and hold still",
  bad_frames: "Not enough camera frames captured",
  nobody_enrolled: "No faces enrolled yet",
  member_not_enrolled: "This member has not enrolled a face",
  ok: "Verified",
};
export const reasonText = (code: string) => REASONS[code] ?? code;

Object.assign(REASONS, {
  not_allowed_for_app: "You are not allowed to use this application",
  trust_too_low: "This action needs a stronger check (ID card + face)",
  challenge_invalid: "The check expired. Please try again",
});
