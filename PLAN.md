# Face Lock Security System — Modernization Plan

Status: **REVISION 3 (Django, portfolio goal, multi-tenant organizations, unlock-as-a-service). Awaiting approval. No code has been written.**
Date: 2026-12-16. Source project (read-only): `E:\Miniproject`. Everything new lives only in `E:\Projects\FaceLockSecuritySystem`.

---

## 1. What the existing project is (audit)

`E:\Miniproject` is not one app. It is a college mini-project folder (~740 MB, mostly venvs, two zips and tutorial downloads) holding many overlapping experiments of one idea: **an entry-pass / attendance security system that combines an ID card with a QR code and a face match.**

| Folder | What it does |
|---|---|
| `New Project/`, `search/`, `1/`, `Sona/` | `Idgenerator.py` draws an "Entry Pass" ID card (PIL) with a random ID (191022001–010) and a QR code. `combine.py` / `main.py` scans the QR (pyzbar) and compares the live face to the stored photo (`face_recognition`/dlib). Sample data: `Yash`, `Raj`, `Zoya`… PNG sets (`X.png`, `Xid`, `Xorg`, `Xpass`). |
| `Secured/` | Flask app: `face_recognition` encodes `ImagesAttendance/*`, MJPEG webcam stream, writes `Atten.csv` attendance. Many `main - Copy.py` duplicates. |
| `MiniProject/Security-system-…-master` | Third-party GitHub project (README + `Security_system.py`) and `P1.txt`, a walkthrough of a Flask + OpenCV + KNN attendance app. |
| `Aman/`, `Files/`, `My Project/` | Face capture scripts, tkinter + MySQL data entry (`database.py`), barcode/QR scanners, plain HTML/CSS front page. |
| `CNN Models/` | Downloaded tutorials (Face-Recognition, keypoint CNNs, Flask realtime detection). Reference only. |
| `import cv2.py`, `face.py` (root) | LBPH recognizer demo and a tkinter form. |

Most-used libraries across the code: OpenCV (34 files), face_recognition/dlib (20), Flask (7), qrcode/pyzbar, mysql-connector, openpyxl/xlrd, Tk, a little TensorFlow.

### Problems found
1. **Weak recognition.** Haar cascade detection and LBPH/KNN fail on angles, glasses and low light. `face_recognition` (dlib, 2017-era, ~99.4% LFW) is unmaintained, needs CMake/C++ build tools on Windows, and is the main install headache (a CMake wheel sits in the venv).
2. **No liveness / anti-spoofing at all.** A printed photo or a phone screen would unlock the system. For a *security* system this is the central flaw.
3. **QR + ID is trivially forgeable.** QR content is a plain random ID with no signature; anyone can generate one.
4. **Fragile code.** Heavy duplication (`Copy`, `Copy (2)`), hardcoded paths, scripts using `input()`, global state, `[0]` on empty encodings (crash when no face), CSV file as database, MySQL creds style code, commented-out dead code.
5. **No separation of layers, no tests, no config, no README, no requirements.txt, no git.**
6. **Privacy/security gaps.** Face photos and IDs stored as plain files/CSV, no consent, no encryption, no admin login, no audit log, no data deletion.
7. **No real UI.** One static page and a Tk form.

## 2. Research summary (late 2026)

- **Detection + recognition:** The open-source standard is still the InsightFace family: SCRFD detector + ArcFace embeddings (ResNet50 "buffalo_l" or MobileFaceNet "buffalo_s"), run through ONNX Runtime. **Licensing caveat:** the InsightFace library is MIT, but its pretrained model packs are for non-commercial research only ([InsightFace README](https://raw.githubusercontent.com/deepinsight/insightface/HEAD/README.md), [model-pack notes](https://localai.io/docs/features/face-recognition/)). That is fine for a college project but not for selling it.
- **Permissive alternative:** OpenCV Zoo's **YuNet (MIT) detector + SFace recognizer (Apache-2.0)**, built into OpenCV (`cv2.FaceDetectorYN`, `cv2.FaceRecognizerSF`). One comparison reports a YuNet + AuraFace R100 (Apache-2.0) setup at 99.56% vs 99.83% for SCRFD + ArcFace R50 ([source](https://localai.io/docs/features/face-recognition/)). Small accuracy loss, clean license, no dlib/CMake.
- **Liveness:** Passive RGB liveness (single camera, no extra hardware) such as **MiniFASNet** (80×80, runs in ms on CPU) is the practical choice. I could not verify the MiniFASNet weight license, so this must be checked before any commercial use. Add an **active challenge** (random blink / turn head / smile) using MediaPipe Face Landmarker to defeat photos and replay.
- **Standards that buyers expect:** ISO/IEC 30107-3 presentation-attack-detection testing (iBeta Level 1/2) is increasingly table stakes for enterprise/government ([Biometric Update on SAFR](https://www.biometricupdate.com/202503/safr-aces-biometric-pad-standard-compliance-test-by-ibeta), [MarkWide](https://markwideresearch.com/biometric-authentication-solution-market)). Deepfake/injection attacks are the stated new threat. A student project cannot be certified, but we can design against the same attack classes and report our own test results.
- **Market:** Facial recognition is a roughly $8–10B market in 2026 with access control the largest segment (~36–47% by different analysts) ([Grand View](https://grandviewresearch.com/industry-analysis/facial-recognition-market), [MarketsandMarkets](https://www.marketsandmarkets.com/ResearchInsight/facial-recognition-market.asp), [Biometric Update 2026 access-control guide](https://www.biometricupdate.com/202604/2026-biometric-physical-access-control-market-report-and-buyers-guide)). My search did not return vendor-level detail, so I will not make claims about specific products (Hikvision, FaceTec, etc.) until you want me to research them. Common product features, which I'd use as the feature checklist: enrol/verify/identify, liveness, door/relay integration, attendance logs, admin dashboard, watchlists, audit trail, privacy controls.

## 3. Proposed target product (revised after your answers)

**Your answers:** college project now, to be shown to employers as a personal portfolio piece; software only (no door hardware); keep the core idea (ID card + QR + face); Django is fine; about 10,000 users.

**"FaceLock"**: a web-based access and attendance system. A person presents their ID-card QR code and their face to a webcam; the system checks the QR is genuine, that a live person is in front of the camera, and that the face matches the card's owner; then it logs the event as access granted or denied.

### Why these answers change the plan
- **Portfolio goal:** employers look at the README, a live demo, screenshots/GIF, tests, CI, clean architecture and a written evaluation. So the plan adds a demo mode, an evaluation report (accuracy and spoof-attack results), Docker one-command start, and GitHub Actions. Permissive-license models are also the safer thing to show publicly.
- **Software only:** the door-relay feature is dropped. "Access granted/denied" is shown on screen and logged. A webhook hook can be mentioned as future work only.
- **Core idea kept:** ID card generation, QR scan and face match stay as the main flow (QR becomes signed, see below).
- **Django:** one framework for API, admin, auth and ORM, which is a good fit for 10k users and shows full-stack skills.
- **10,000 users:** 10k × 512 floats is about 20 MB, so 1:N identification can be one NumPy matrix multiply held in memory (milliseconds). PostgreSQL is the real database; SQLite only for quick local dev. In the normal flow the QR narrows the check to 1:1, which is faster and more accurate; 1:N is an optional "walk-up" mode.

### Features
- Enrol users with guided photos and quality checks (blur, pose, brightness, one face only)
- **1:1 verification** (QR identity vs live face) and optional **1:N identification**, adjustable threshold
- **Passive + active liveness** (anti-photo, anti-screen)
- **Signed QR passes** (HMAC/JWT with expiry and revocation) and an upgraded **ID-card generator** (card PNG/PDF with photo and QR)
- Browser scan page using the webcam
- Admin dashboard: users, attendance, access log, reports, CSV/Excel export, charts
- Audit log, role-based login (admin/operator), rate-limit and lockout
- Privacy: embeddings stored instead of raw photos by default, encrypted at rest, consent flag, delete-user removes biometrics
- Demo mode with seeded sample users (from `E:\Miniproject\1` images, copied)

### Tech stack and reasons
| Layer | Choice | Why |
|---|---|---|
| Backend | **Python 3.12 + Django 5 + Django REST Framework** | Your choice. Batteries included (ORM, auth, migrations, admin site), and Python keeps the old AI code reusable. DRF gives a clean JSON API for the React front end. |
| Face AI | **ONNX Runtime + YuNet detector + SFace recogniser** by default; InsightFace SCRFD+ArcFace optional via a setting | Removes dlib/CMake install pain; permissive licenses (InsightFace model packs are non-commercial only); CPU-fast. |
| Liveness | MiniFASNet (ONNX) + random challenge (blink/turn head) with MediaPipe landmarks | Works on a plain webcam. Weight license to be verified. |
| Database | **PostgreSQL** (Docker); SQLite for dev; Django migrations | Right for 10k users plus logs. pgvector is optional later; NumPy in-memory search is enough now. |
| Cache/queue | Redis only if needed later (not in v1) | Avoid needless complexity. |
| Live scanning | Browser posts frames over HTTP (~4–5 fps) in v1; Django Channels WebSocket as an upgrade | Simple and reliable first, upgrade if it feels slow. |
| QR | `segno` to generate, OpenCV `QRCodeDetector` to read; signed payload | No pyzbar DLL issues on Windows. |
| Frontend | **React 19 + TypeScript + Vite + Tailwind**, talking to the DRF API | Modern, impressive to employers, camera overlay UI suits React. Django templates were the alternative; I recommend React for portfolio value. |
| Auth | Django auth + JWT (SimpleJWT), argon2 hashing | Standard and secure. |
| Tooling | pytest-django, ruff, pre-commit, Docker Compose, GitHub Actions, `.env` config | Reproducible, testable, shows professional practice. |

### Revision 3: multi-tenant organizations and "unlock any application"
New requirement from you: an **organization registers with FaceLock, then its members get an ID card; a member can unlock security or any application by face scan or by ID-card scan.**

**How it works**
1. **Organization registers** (name, domain, admin account, limits). It becomes a *tenant*: its members, cards, faces, logs and settings are isolated from every other organization.
2. **Org admin enrols members**; each member gets an **organization-branded ID card** (org name/logo, member photo, signed QR, member number). Cards can be revoked or reissued.
3. **Unlock methods**, set per organization or per application: **face only**, **card (QR) only**, or **both (strongest)**. Face always goes through liveness.
4. **"Unlock any application":** FaceLock acts as an unlock/login provider. An organization registers an **application** (website, internal tool, or a protected resource) and gets a client ID/secret. The app sends the user to a FaceLock scan page (OpenID Connect / OAuth2 authorization-code flow) or calls a REST verify endpoint, and receives a signed token saying "member X of org Y was verified by face/card at time T". I will include a small **demo client app** in the repo that unlocks this way, which makes a strong portfolio demo.
5. **Cross-tenant safety:** a face scan is only compared against the members of the organization (and application) it was requested for, never against everyone. This keeps matching fast and stops one tenant discovering another's people.

**FaceLock as the security gate for other applications (replaces door/gate idea):** the "gate" is software. Any application that needs protection puts FaceLock in front of it, in one of three ways:
1. **Redirect gate (OIDC):** the app sends unauthenticated visitors to FaceLock; after face/card unlock they return with a signed token. Best for apps you can edit.
2. **Forward-auth gate (reverse proxy):** nginx/Traefik asks a FaceLock `/gate/check` endpoint before serving each request, so even apps you cannot edit are protected without code changes.
3. **Verify API / SDK:** a small Python and JavaScript middleware snippet that calls the verify endpoint, for step-up checks on sensitive actions (e.g. "confirm with face before transferring money").
Gate policies per application: allowed members/groups, unlock mode (face / card / both), session length, re-check interval, and an allow/deny log per attempt. The demo will include a **sample protected app** (e.g. a fake "Payroll" dashboard) that cannot be opened without passing FaceLock, shown in the README GIF.

**Why this design**
- OIDC/OAuth2 is the standard way apps accept external sign-in, so any application can integrate without custom code, and employers recognize it.
- Row-level tenant isolation (an `organization_id` on every tenant table, enforced in the repositories layer and covered by tests) is the simplest safe multi-tenancy for Postgres at this scale. A database per tenant would be overkill.
- Per-organization settings (unlock mode, threshold, retention) let each customer choose security vs convenience.

**Added features:** organization self-registration and onboarding; org admin / member roles plus a platform super-admin; CSV bulk member import and self-enrolment link with consent; branded ID cards (PNG/PDF) with revoke/reissue; application registry, OIDC endpoints, REST verify API with API keys, signed tokens, webhooks; per-tenant audit log and usage dashboard; per-tenant data export/delete.

**Scale:** up to 10,000 members per organization is handled by in-memory matching per tenant; many smaller tenants are cheaper still.

## 4. Folder structure (your required layout, adapted to Django)

```
FaceLockSecuritySystem/
  PLAN.md  HISTORY.md  README.md  docker-compose.yml  .env.example
  backend/
    manage.py
    config/                   # Django project: settings (base/dev/prod), urls, asgi/wsgi
    apps/
      accounts/  organizations/  members/  enrollment/  verification/
      applications/  oidc/  attendance/  passes/  audit/
        # every app uses the same layers:
        models/               # Django models
        serializers/          # request/response validation
        routes/               # urls.py: URL -> controller
        controllers/          # thin API views: parse request, call service, return response
        services/             # business rules (face, liveness, QR, matching, attendance)
        repositories/         # ALL database queries (wrap the ORM)
        utils/                # helpers
        tests/
    core/                     # shared: face engine adapters, crypto, image utils, exceptions
      utils/
    models_onnx/              # downloaded model files (git-ignored, fetched by script)
    requirements/             # base.txt dev.txt prod.txt
  frontend/
    src/
      pages/                  # Login, Dashboard, Enroll, Scan, Users, Attendance, AuditLog
      components/             # CameraView, FaceOverlay, LivenessPrompt, DataTable, Navbar...
      services/               # api client, auth, scan service
      utils/  hooks/  types/
  scripts/                    # model download, seed demo data, import legacy images
  docs/                       # architecture diagram, evaluation report, screenshots
  legacy-notes/               # mapping of old scripts to new modules
```
Reason: Django usually puts logic in views and models. Your required layering keeps views thin (controllers), logic testable without HTTP (services), and the database swappable and mockable (repositories).

## 5. Phased implementation
1. **Foundation:** scaffold backend and frontend, settings, Docker, Postgres, auth, CI, README skeleton, test harness, and the organization (tenant) model with isolation tests.
2. **Organizations, members + enrolment:** org registration, roles, models, repositories, enrolment API and wizard with quality gate.
3. **Face engine:** detection, embeddings, 1:1 verify and 1:N identify; calibrate threshold on the sample images.
4. **Liveness:** passive model then active challenge; build a small spoof test set (photo on phone, print, replay) and record results.
5. **QR passes + org ID cards:** signed QR, branded card generator, face / card / both unlock modes, revocation.
5b. **Applications + security gate:** application registry, gate policies, OIDC authorization-code flow, forward-auth `/gate/check`, REST verify API and small SDK snippets, demo protected app.
6. **Frontend + dashboard:** scan page, attendance reports, charts, audit log.
7. **Hardening + portfolio polish:** encryption, rate limits, load test at 10k synthetic users, demo mode, README with GIF/screenshots, evaluation report, architecture diagram.

Each phase ends with tested code and a HISTORY.md entry. Nothing is zipped, and `E:\Miniproject` is never modified.

## 6. Defaults I'm assuming (tell me to change them)
- Permissive models (YuNet + SFace) by default.
- React front end with Django REST API.
- Raw photos not kept after enrolment except the ID-card portrait, which is optional per user.
- Sample faces from your project (Yash, Raj, Zoya, etc.) used only as local demo data and git-ignored by default, since they are real people's photos. Public repo gets synthetic or consented images only.

## 7. Remaining question
Do you approve this plan (revision 3), or want changes? Unless you say otherwise I'll default to OIDC for app integration, with face-only, card-only or both selectable per application.

## 8. Risks
- Passive liveness cannot stop high-quality deepfakes or camera injection; the active challenge and signed flow reduce but do not eliminate this. I will document this honestly in the evaluation report.
- Webcam quality and low light affect accuracy; the quality gate rejects bad frames.
- Face data is sensitive; consent and deletion are built in, but legal needs depend on where it is deployed.

## 9. Revision 4: staged releases and real demo apps (from your latest replies)
- **Demo centrepiece = your existing apps (e.g. the Healthcare app), not a fake payroll page.** FaceLock will protect them through the gate modes in section 3. Healthcare data is sensitive, so it is a strong, realistic use case for face + card + liveness. I need the app's location/stack (see open item below); I will only read it, and integrate through the gate (redirect, proxy, or small middleware) so its code changes stay minimal and live in this folder's `demo-apps/` copy or adapter.
- **Staged releases (suggestion accepted):**
  - **v1:** single organization, enrolment, face + QR unlock, liveness, admin dashboard, gate protecting one of your apps.
  - **v2:** multi-tenant organizations, org-branded ID cards, self-registration.
  - **v3:** all gate modes (OIDC, reverse-proxy forward-auth, SDK), per-app policies, trust level in tokens, more demo apps.
  The data model is tenant-aware from day one (an organization row exists in v1), so v2 does not need a rewrite.
- **Defaults accepted:** face + card together is the default unlock mode; face-only is opt-in per application; unlock tokens carry a **trust level** (high = face + card + active liveness, medium = face alone); an honest security/evaluation page is part of v1.

**Open item:** where is the Healthcare app (folder path, language/framework)?
