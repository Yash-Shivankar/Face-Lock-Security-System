"""Active liveness: a random head-turn challenge verified on the server.

What it stops: a still photo or a printed/screen photo held up to the camera (it cannot turn its
head on demand and in the direction asked), and a pre-recorded clip that does not match the random
direction. What it does NOT stop (documented honestly in docs/SECURITY.md): a real-time deepfake or
camera-injection attack, or a high-quality replay that happens to match the requested direction.

The challenge is a signed, expiring token (no server memory), and each one can be used once; spent
nonces live in the database, so this works with several web workers.
"""
import random
import secrets
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.db import IntegrityError
from django.utils import timezone

from apps.verification.models import ChallengeUse
from apps.verification.utils.yaw import yaw_ratio
from core.exceptions import FaceLockError

SALT = "facelock.liveness.v1"


def issue_challenge(org) -> dict:
    ttl = settings.FACELOCK["CHALLENGE_TTL_SECONDS"]
    direction = random.choice(["left", "right"])
    token = signing.dumps({"o": org.id, "d": direction, "n": secrets.token_hex(12)}, salt=SALT)
    return {"challenge_id": token, "direction": direction, "expires_in": ttl}


def consume_challenge(org, challenge_id: str) -> str:
    ttl = settings.FACELOCK["CHALLENGE_TTL_SECONDS"]
    try:
        data = signing.loads(challenge_id or "", salt=SALT, max_age=ttl)
    except signing.BadSignature as exc:  # includes expiry
        raise FaceLockError("Liveness challenge expired or invalid", "challenge_invalid") from exc
    if data.get("o") != org.id:
        raise FaceLockError("Liveness challenge expired or invalid", "challenge_invalid")
    try:
        ChallengeUse.objects.create(nonce=data["n"])
    except IntegrityError as exc:
        raise FaceLockError("Liveness challenge already used", "challenge_invalid") from exc
    if random.random() < 0.02:  # opportunistic cleanup of old nonces
        ChallengeUse.objects.filter(used_at__lt=timezone.now() - timedelta(minutes=10)).delete()
    return data["d"]


def evaluate(yaws: list[float], direction: str) -> tuple[bool, str]:
    """yaws are in frame order. Need a neutral pose, then a turn in the requested direction."""
    cfg = settings.FACELOCK
    sign = 1.0 if direction == "left" else -1.0
    neutral_seen = False
    for r in yaws:
        if abs(r) <= cfg["YAW_NEUTRAL_MAX"]:
            neutral_seen = True
        elif neutral_seen and r * sign >= cfg["YAW_TURN_MIN"]:
            return True, "ok"
    if not neutral_seen:
        return False, "no_neutral_pose"
    return False, "turn_not_detected"


def yaws_from_faces(faces) -> list[float]:
    return [yaw_ratio(f.landmarks) for f in faces]
