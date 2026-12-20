"""Unlock decision: ID card (signed QR) and/or live face, according to the organization's mode.

Trust levels reported to callers:
  high   = valid card + live face matching the card owner (+ active liveness)
  medium = live face identified within the organization
  low    = card only (anyone holding the card could pass)
"""
import logging

import numpy as np
from django.conf import settings

from apps.attendance.services import attendance_service
from apps.enrollment.services import enrollment_service
from apps.members.repositories import member_repository
from apps.passes.services import card_service
from apps.verification.services import liveness_service
from apps.verification.utils.yaw import yaw_ratio
from core import passive_liveness
from core.exceptions import FaceLockError
from core.face_engine import FaceEngine
from core.utils.image_utils import decode_image

logger = logging.getLogger(__name__)


class Decision:
    """Outcome of one unlock attempt. `member` is the model instance (only set when granted)."""

    __slots__ = ("granted", "method", "trust", "score", "reason", "member")

    def __init__(self, granted, method, trust, score, reason, member):
        self.granted, self.method, self.trust = granted, method, trust
        self.score, self.reason, self.member = score, reason, member

    def as_dict(self) -> dict:
        m = self.member if self.granted else None
        return {
            "granted": self.granted, "reason": self.reason, "method": self.method, "trust": self.trust, "score": self.score,
            "member": {"id": m.id, "member_no": m.member_no, "full_name": m.full_name} if m else None,
        }


def _deny(org, method, reason, member=None, score=None):
    return Decision(False, method, "none", score, reason, member)


def _grant(org, method, member, trust, score):
    return Decision(True, method, trust, score, "ok", member)


def _card_member(org, qr_token, card_image_b64):
    token = qr_token
    if not token and card_image_b64:
        token = card_service.decode_qr_from_image(decode_image(card_image_b64))
    return card_service.resolve_token(org, token) if token else None


def _live_embedding(org, frames_b64, challenge_id):
    """Run liveness on the frame burst and return the embedding of the most frontal frame, or an error code."""
    cfg = settings.FACELOCK
    if not frames_b64 or not (cfg["MIN_LIVENESS_FRAMES"] <= len(frames_b64) <= cfg["MAX_LIVENESS_FRAMES"]):
        return None, "bad_frames"
    direction = liveness_service.consume_challenge(org, challenge_id)
    engine = FaceEngine.get()
    imgs, faces, yaws = [], [], []
    ok = False
    for b64 in frames_b64:
        img = decode_image(b64)
        found = engine.detect(img)
        if len(found) != 1:  # none, or someone else walked in: reject the whole attempt
            return None, "face_not_single"
        imgs.append(img)
        faces.append(found[0])
        yaws.append(yaw_ratio(found[0].landmarks))
        ok, _ = liveness_service.evaluate(yaws, direction)
        if ok:  # challenge satisfied: skip decoding/detecting the remaining frames
            break
    if not ok:
        return None, "liveness_failed"
    best = int(np.argmin([abs(y) for y in yaws]))
    try:
        engine.check_quality(imgs[best], faces[best])
    except FaceLockError:
        return None, "poor_quality"
    mode = cfg["PASSIVE_LIVENESS"]
    if mode != "off":
        passive = passive_liveness.analyze(imgs[best], faces[best].box)
        logger.info("passive liveness org=%s moire_peak=%s suspicious=%s", org.id, passive.moire_peak, passive.suspicious)
        if passive.suspicious and mode == "enforce":
            return None, "spoof_suspected"
    emb = engine.embed(imgs[best], faces[best])
    # Same person must appear in the turned frame too (prevents swapping the face mid-clip).
    worst = int(np.argmax([abs(y) for y in yaws]))
    if float(np.dot(emb, engine.embed(imgs[worst], faces[worst]))) < org.match_threshold - 0.1:
        return None, "face_changed"
    return emb, "ok"


def verify(org, qr_token=None, card_image_b64=None, frames_b64=None, challenge_id=None) -> dict:
    """Unlock-station check using the organization's own unlock mode."""
    return decide(org, org.unlock_mode, qr_token, card_image_b64, frames_b64, challenge_id).as_dict()


def decide(org, mode, qr_token=None, card_image_b64=None, frames_b64=None, challenge_id=None,
           application=None) -> Decision:
    """Run the check in the given mode and log the attempt."""
    return record(org, evaluate(org, mode, qr_token, card_image_b64, frames_b64, challenge_id), application)


def evaluate(org, mode, qr_token=None, card_image_b64=None, frames_b64=None, challenge_id=None) -> Decision:
    """Run the check without logging, so a caller can apply extra policy (e.g. app access rules) first."""
    return _decide(org, mode, qr_token, card_image_b64, frames_b64, challenge_id)


def record(org, d: Decision, application=None) -> Decision:
    attendance_service.log_attempt(
        org, d.member, d.method, d.granted, d.trust, d.score, "" if d.granted else d.reason, application=application
    )
    return d


def _decide(org, mode, qr_token, card_image_b64, frames_b64, challenge_id) -> Decision:
    card_member = _card_member(org, qr_token, card_image_b64)

    if mode == "card":
        return _grant(org, "card", card_member, "low", None) if card_member else _deny(org, "card", "card_invalid")

    if mode == "both" and not card_member:
        return _deny(org, "both", "card_invalid")

    emb, code = _live_embedding(org, frames_b64, challenge_id)
    if emb is None:
        return _deny(org, mode, code, member=card_member)

    ids, mat = enrollment_service.get_matrix(org)
    if mat.shape[0] == 0:
        return _deny(org, mode, "nobody_enrolled")
    if mode == "both":
        # 1:1 — only the card owner's templates are scored, not the whole organization.
        mask = ids == card_member.id
        if not mask.any():
            return _deny(org, mode, "member_not_enrolled", member=card_member)
        score = float((mat[mask] @ emb).max())
        if score >= org.match_threshold:
            return _grant(org, "both", card_member, "high", round(score, 4))
        return _deny(org, mode, "face_mismatch", member=card_member, score=round(score, 4))

    # face only: identify within this organization (1:N)
    # Searching many people multiplies the chance of a lookalike, so require a higher score AND a clear
    # gap to the best *other* member (otherwise the match is ambiguous and is refused).
    cfg = settings.FACELOCK
    scores = mat @ emb
    i = int(np.argmax(scores))
    score = float(scores[i])
    others = scores[ids != ids[i]]
    runner_up = float(others.max()) if others.size else 0.0
    if score < org.match_threshold + cfg["IDENTIFY_EXTRA_THRESHOLD"] or score - runner_up < cfg["IDENTIFY_MARGIN"]:
        return _deny(org, mode, "face_unknown", score=round(score, 4))
    member = member_repository.get(org, int(ids[i]))
    if not member or not member.is_active:
        return _deny(org, mode, "face_unknown")
    return _grant(org, "face", member, "medium", round(score, 4))
