# FaceLock security notes

Honest summary of what is protected, what is not, and why.

## Unlock modes and trust levels
| Mode | What is checked | Trust reported |
|---|---|---|
| Card + face (default) | signed, unexpired, unrevoked ID-card QR **and** a live face that matches the card owner | **high** |
| Face only | live face identified among the organization's members (stricter threshold + margin to runner-up) | medium |
| Card only | valid ID-card QR | low (anyone holding the card passes) |

## Design decisions and why
- **Signed QR cards.** The QR holds `member id + card id + expiry + HMAC`. The original project stored a plain ID number anyone could print. Cards can be revoked server-side and reissuing revokes the old card.
- **Server-verified liveness.** The browser records a short burst of frames after the server issues a random "turn left/right" challenge. The *server* measures head yaw from face landmarks, so a tampered browser cannot just claim "alive". Challenges are signed, expire in 30 s and are single use (replays are rejected, also across several workers).
- **Face data.** Only 128-number templates are stored, encrypted with Fernet (set `FACELOCK_TEMPLATE_KEY` in production). Enrolment requires recorded consent. Deleting a member or their biometrics removes the templates. Photos are not kept.
- **Tenant isolation.** Every query goes through repositories that filter by organization. Card tokens and face searches are resolved inside one organization only. Tests cover cross-tenant access.
- **Personal accounts** are a one-person organization, so they use the same isolation and unlock logic.
- **Throttling** on login, registration, enrolment and verify; Argon2 password hashing; 10+ character passwords.

## Known limits (not hidden)
- The liveness check **does not defeat** a real-time deepfake, a virtual camera that injects video, or a high-quality replay that happens to turn the requested way. It stops static photos, printed/screen photos and wrong-direction clips. It is not ISO/IEC 30107-3 certified. A passive moire heuristic (`FACELOCK_PASSIVE_LIVENESS=off|log|enforce`, default `log`) adds a weak extra signal against screen replays; it is not a trained model, was only tuned on synthetic data, and cannot catch prints or masks. A trained detector (e.g. MiniFASNet, after checking its licence) remains future work.
- Face recognition accuracy depends on the model and camera. The bundled OpenCV SFace model is permissively licensed but modest: on poor webcam photos we measured different people scoring up to ~0.6 cosine similarity, so the default threshold is 0.5 (1:1) and 0.65 (face-only) and must be **calibrated on real data** with `scripts/evaluate.py`. A stronger recogniser can be plugged into `core/face_engine.py`.
- Browsers only expose the camera on `localhost` or HTTPS.
- The development setup uses SQLite and a local secret key. Production needs PostgreSQL, a real `DJANGO_SECRET_KEY`, a Fernet key and HTTPS.
