"""Enrolment: turn photos into encrypted face templates, and keep an in-memory matrix per organization.

Scale note: 10,000 members x ~3 templates x 128 float32 = ~15 MB per organization, so identification
is a single matrix-vector product held in memory (milliseconds) instead of a vector database.
"""
import threading

import numpy as np
from django.core import signing
from django.utils import timezone

from apps.audit.services import audit_service
from apps.enrollment.repositories import template_repository as repo
from core.exceptions import FaceLockError
from core.face_engine import FaceEngine
from core.utils.crypto import decrypt_bytes, encrypt_bytes
from core.utils.image_utils import decode_image

MAX_TEMPLATES_PER_MEMBER = 5
MIN_PHOTOS = 1

_cache: dict[int, tuple[tuple[int, int], np.ndarray, np.ndarray]] = {}  # org id -> (signature, ids, matrix)
_cache_lock = threading.Lock()


def invalidate_cache(org) -> None:
    with _cache_lock:
        _cache.pop(org.id, None)


def get_matrix(org) -> tuple[np.ndarray, np.ndarray]:
    """Return (member_ids[n], embeddings[n,128]) for the organization.

    The cache is checked against a cheap DB fingerprint on every call, so a change made by another
    web worker (enrol, delete, deactivate) is noticed immediately instead of serving stale faces.
    """
    sig = repo.signature_for_org(org)
    with _cache_lock:
        hit = _cache.get(org.id)
    if hit is not None and hit[0] == sig:
        return hit[1], hit[2]
    rows = repo.all_for_org(org)
    if rows:
        ids = np.array([r[0] for r in rows], dtype=np.int64)
        mat = np.vstack([np.frombuffer(decrypt_bytes(r[1]), dtype=np.float32) for r in rows])
    else:
        ids, mat = np.empty(0, dtype=np.int64), np.empty((0, 128), dtype=np.float32)
    with _cache_lock:
        _cache[org.id] = (sig, ids, mat)
    return ids, mat


def enroll(org, actor, member, images_b64: list[str], replace: bool = True) -> int:
    if not member.consent_at:
        raise FaceLockError("Member has not given consent to biometric processing", "no_consent")
    if not images_b64 or len(images_b64) > 10:
        raise FaceLockError("Send between 1 and 10 photos", "bad_request")
    engine = FaceEngine.get()
    vectors = []
    for i, b64 in enumerate(images_b64):
        img = decode_image(b64)
        try:
            face = engine.single_face(img)
        except FaceLockError as exc:
            raise FaceLockError(f"Photo {i + 1}: {exc.message}", exc.code) from exc
        vectors.append(engine.embed(img, face))
    # The photos must be the same person: compare each against the first.
    for v in vectors[1:]:
        if float(np.dot(vectors[0], v)) < org.match_threshold:
            raise FaceLockError("Photos appear to show different people", "inconsistent_photos")
    if replace:
        repo.delete_for_member(member)
    room = MAX_TEMPLATES_PER_MEMBER - (0 if replace else repo.count_for_member(member))
    for v in vectors[:max(room, 0)]:
        repo.add(member, encrypt_bytes(v.astype(np.float32).tobytes()))
    invalidate_cache(org)
    audit_service.record(org, actor, "member.enrolled", {"member_id": member.id, "photos": len(vectors)})
    return repo.count_for_member(member)


def delete_biometrics(org, actor, member) -> int:
    n = repo.delete_for_member(member)
    invalidate_cache(org)
    audit_service.record(org, actor, "member.biometrics_deleted", {"member_id": member.id})
    return n


# ---------------------------------------------------------------- self-enrolment links
LINK_SALT = "facelock.self-enrol"
LINK_TTL_SECONDS = 7 * 24 * 3600


def make_enrol_link(org, actor, member) -> dict:
    """Admin creates a link so the person enrols their own face on their own device.

    Why a signed, expiring token instead of a database table: nothing to clean up, cannot be guessed or edited.
    It is effectively single-use because it is refused once the member already has face templates; an admin can
    delete the biometrics to issue a fresh one."""
    if repo.count_for_member(member):
        raise FaceLockError("Member is already enrolled; delete their face data first to reissue a link", "already_enrolled")
    token = signing.dumps({"m": member.id, "o": org.id}, salt=LINK_SALT)
    audit_service.record(org, actor, "member.enrol_link_created", {"member_id": member.id})
    return {"token": token, "path": f"/enroll/{token}", "expires_in": LINK_TTL_SECONDS}


def resolve_enrol_link(token: str):
    """Return the member a valid, unused link belongs to; never reveals why an invalid one failed."""
    from apps.members.models import Member

    try:
        data = signing.loads(token, salt=LINK_SALT, max_age=LINK_TTL_SECONDS)
        member = Member.objects.select_related("organization").get(pk=data["m"], organization_id=data["o"], is_active=True)
    except (signing.BadSignature, Member.DoesNotExist, KeyError):
        raise FaceLockError("This enrolment link is invalid or has expired", "bad_link") from None
    if repo.count_for_member(member):
        raise FaceLockError("This enrolment link was already used", "bad_link")
    return member


def self_enroll(token: str, consent: bool, images_b64: list[str]) -> int:
    member = resolve_enrol_link(token)
    if not consent:
        raise FaceLockError("You must agree to face-data processing to enrol", "no_consent")
    org = member.organization
    if not member.consent_at:
        member.consent_at = timezone.now()
        member.save(update_fields=["consent_at"])
    count = enroll(org, None, member, images_b64, replace=True)
    audit_service.record(org, None, "member.self_enrolled", {"member_id": member.id})
    return count
