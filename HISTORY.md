# History / Changelog

## 2026-12-16 — Planning phase
- Audited `E:\Miniproject` (read-only): many overlapping experiments (OpenCV/Haar, face_recognition/dlib, Flask, QR + ID card, MySQL/CSV). No code changed there.
- Researched current face recognition, liveness and market info (InsightFace/SCRFD/ArcFace, YuNet/SFace, MiniFASNet, ISO 30107-3).
- Created `PLAN.md` (modernization proposal) and this file.
- **No implementation yet.** Waiting for the user's approval and answers to open questions in PLAN.md section 7.

## 2026-12-16 — Plan revision 2
- User answers: portfolio piece for employers, software only, keep ID+QR+face idea, Django preferred, ~10,000 users.
- Updated PLAN.md: FastAPI replaced by Django 5 + DRF, PostgreSQL, door-relay dropped, 10k-user matching strategy, portfolio polish tasks, Django-adapted routes/controllers/services/repositories/utils layout.
- Still no implementation; waiting for explicit approval.

## 2026-12-16 — Plan revision 3
- User asked for multi-tenancy: organizations register, members get org ID cards, and can unlock security or any application by face scan or ID-card scan.
- PLAN.md updated: tenant isolation, org-branded cards, unlock modes (face/card/both), applications registry with OIDC + REST verify API, demo client app, new phase 5b, new apps in folder layout.
- Still no implementation; waiting for explicit approval.

## 2026-12-16 — Plan revision 3b
- User: use FaceLock as a software security gate in front of other applications instead of doors/gates.
- PLAN.md: added gate modes (OIDC redirect, reverse-proxy forward-auth, verify API/SDK), per-app gate policies, protected-app demo; phase 5b renamed.
- Still no implementation; waiting for approval.

## 2026-12-16 — Plan revision 4
- User: existing Healthcare and other apps will be the demo centrepiece; other suggestions OK.
- PLAN.md section 9 added: staged releases v1/v2/v3, real demo apps, trust levels, defaults. Awaiting final go and the Healthcare app location.

## 2026-12-17 — v1 build (backend + frontend)
- Approved to build; environment: Python 3.12 venv in `backend/.venv`, Node 22.
- **Backend (Django 5 + DRF):** apps `accounts, organizations, members, enrollment, verification, passes, attendance, audit`, each with models/serializers/routes/controllers/services/repositories/utils/tests. Core: `core/face_engine.py` (YuNet + SFace), crypto, image utils, error handling.
- **Validated and fixed work in progress:**
  - Liveness challenges were kept in process memory; now signed + expiring, spent nonces stored in DB (multi-worker safe, replay rejected).
  - In-memory face matrix cache could go stale across workers; now checked against a DB fingerprint per call.
  - Member list had an N+1 query; now annotated. Search used queryset `|`; now a `Q` filter.
  - Migration baked a stale default threshold; migrations regenerated.
  - Real-photo test on sample data: different people reached cosine ~0.6 with SFace on poor webcam images; default threshold raised to 0.5 (1:1), face-only (1:N) now needs +0.15 and an 0.08 gap to the runner-up. Several legacy photos were correctly rejected (backlit/turned/too small).
- **Personal and organizational accounts:** `POST /api/auth/register/personal|organization/`. Personal = one-person tenant (single member linked to the user); organization = tenant with admin who enrols members. `Organization.kind`, `Member.user` added.
- **Frontend (React + TS + Vite):** login, register (personal/organization tabs), dashboard, members, member detail, my account, unlock station (card capture + head-turn liveness), activity + audit, settings.
- Tooling: ruff config, GitHub Actions CI, `scripts/download_models.py`, `scripts/evaluate.py`, docs/SECURITY.md, README.
- Tests: 24 backend tests passing (QR signing, liveness, tenant isolation, registration, real-photo pipeline).

## 2026-12-17 — Optimization pass + Redux Toolkit frontend
- **Frontend moved to React + Redux Toolkit with one centralized API store.**
  - `src/services/api.ts`: every endpoint declared once with RTK Query (generated hooks, caching, de-duplicated requests, tag-based cache invalidation so lists refresh after a change, automatic token refresh on 401 with a single shared refresh call).
  - `src/store/authSlice.ts` + `src/store/index.ts`: auth state in Redux; a listener middleware saves tokens and wipes the API cache on sign-out. Removed the old React context and per-page fetch services.
  - Pages are lazy-loaded (one chunk per page); member search is debounced; dashboard polls every 15 s instead of reloading everything.
  - Card PNGs are stored as data URLs so the Redux cache stays serializable.
  - Bug found during browser testing and fixed: signing out caused an infinite update loop (store subscriber re-dispatching); replaced with the listener middleware.
- **Backend optimizations:**
  - Member list is paginated (`?page=&page_size=`, max 100) instead of returning up to 500 rows; search trimmed.
  - Dashboard member count comes from one COUNT query in the activity summary (the UI no longer downloads the member list to count it).
  - Liveness stops decoding frames as soon as the challenge is satisfied; yaw computed once per frame.
  - Card + face (1:1) now scores only the card owner's templates instead of the whole organization.
  - Composite DB indexes on (organization, created_at) for access events and audit log.
- Verified: 25 backend tests pass (new pagination test), ruff clean, `tsc` + production build pass, browser check of organization sign-up, add member, list refresh, token refresh with an expired token, sign-out.

## 2026-12-17 — Stage 3: FaceLock as a security gate for any application
Request: build the "gate for other apps" stage. Yash clarified it must be generic ("I can implement it in
any application"), not tied to one app, so the demo uses a neutral sample app.

- **Why OpenID Connect:** it is the standard every web framework already supports (the protocol behind
  "Sign in with Google"), so any app can adopt FaceLock with configuration rather than custom code.
- New backend app `applications`: per-organization app registry (client id, hashed secret, exact redirect
  URLs, required unlock mode / minimum trust, member allow-list). Admin API `/api/applications/`.
- New backend app `oidc`: authorization-code flow with PKCE, RS256-signed ID/access tokens, JWKS, discovery,
  userinfo. The "login" is the existing face/card check, reused through a refactored
  `verification_service` (`evaluate` / `record` split so app policy is applied before logging).
- **Step-up:** apps can request `acr_values=high` to force card + live face before sensitive actions.
- Access events now record which application was used. Members get a stable opaque `public_id` (OIDC `sub`)
  so apps never see database ids.
- Frontend (Redux Toolkit API store): Applications admin page; public "Sign in with FaceLock" screen at
  `/authorize`; unlock capture extracted into one shared `UnlockCapture` component used by both screens.
- `examples/sample-app` (neutral app, no passwords) + `docs/INTEGRATION.md` (setup for any framework).
- Tests: 11 new OIDC tests (full flow, wrong secret, PKCE, unregistered redirect, https rule, allow-list,
  step-up, cross-tenant, app isolation, discovery). Fixed test throttling leaking between tests.
  Total 35 passed, ruff clean, tsc + production build pass.
- Real end-to-end run with no stubs: sample app → FaceLock → ID-card check → callback → signed in; code replay
  rejected; step-up with card only refused. Applications page checked in the browser (https rule shown,
  secret shown once, list refreshed). Live webcam path still untested (camera blocked in the test browser).
- Migrations regenerated (new tables; pre-release, no data to keep).

## 2026-12-20 — Stage 4: CSV bulk member import (v2 feature)
- `POST /api/members/import/` (org admin only): upload CSV (`member_no, full_name, email`), up to 2,000 rows.
- **Why row-level results and skip-on-duplicate:** one bad line must not block the rest, and re-uploading the same file is safe (idempotent). Response lists created / skipped / per-line errors. Audited as `member.imported`.
- Consent is declared once per import by the admin (members still need a face enrolled separately).
- Frontend: import card on Members page, via the central RTK Query store (`importMembers`).
- Tests: 2 new (create/skip/errors, tenant isolation, idempotency, bad header, personal-account refusal). ruff, tsc, build pass.

## 2026-12-20 — Stage 5: gate for apps you cannot edit (v3 feature)
- `GET /gate/check`: forward-auth endpoint for nginx `auth_request`, Traefik, Caddy. 200 + `X-FaceLock-*` headers, 401 not unlocked, 403 trust too low (`?min_trust=` can only raise the app's own minimum).
- `POST /oidc/introspect` (RFC 7662): app servers confirm a token is still valid. Needs client credentials, and a token issued to another app reports inactive (no cross-app leakage).
- **Why:** OIDC needs the app to cooperate; forward-auth protects legacy/third-party apps with zero code change. Introspection covers apps that want a server-side check.
- Refactor: client authentication extracted to `authenticate_client` and shared by token + introspect.
- Tests: 2 new (gate allow/401/403, introspection scoping and bad secret). `docs/INTEGRATION.md` has the nginx recipe.

## 2026-12-20 — Stage 6: self-enrolment links (v2 feature)
- Admin: `POST /api/enrollment/<member>/link/` returns a signed, 7-day link. Public: `GET/POST /api/enrollment/self/<token>/` shows who it is for, then takes the person's consent + 3 photos.
- **Why signed token, not a table:** nothing to clean up and cannot be guessed. Single-use falls out of the rule "refused once the member has face templates"; admin deleting biometrics allows a new link. Errors never say *why* a link failed.
- Consent is recorded at enrolment (the person agrees themselves, which is stronger than an admin ticking a box). Audit entries `member.enrol_link_created`, `member.self_enrolled`.
- Frontend: "Create self-enrolment link" on the member panel, public `/enroll/:token` page, all calls in the central RTK Query store.
- Tests: 2 new (consent required, single use, garbage/cross-tenant/anonymous refused). Backend 37 pass + 5 skipped (need private sample photos), ruff, tsc, build pass. Live webcam path not exercised in an automated run.

## 2026-12-20 — Stage 7: Docker + PostgreSQL
- `docker-compose.yml`: `db` (Postgres 16, healthcheck), `backend` (gunicorn, migrates on start, non-root user, models fetched at build time), `web` (nginx: React build + reverse proxy for `/api`, `/oidc`, `/gate`, `/.well-known`).
- **Why one nginx origin:** the browser sees a single origin (no CORS), and it is the same layout the forward-auth gate docs assume. Secrets are required env vars (`${VAR:?}`), never defaults. OIDC key and DB data are named volumes.
- Verified: `docker compose config` valid; Django `check` passes with `DJANGO_DEBUG=0` and no pending migrations. **Not verified:** actual image build/run, because the Docker daemon was not running on this machine. Postgres code path is therefore untested against a live Postgres.

## 2026-12-20 — Stage 8: passive anti-spoofing signal
- `core/passive_liveness.py`: moire detector (peak-to-median power in the face crop's frequency spectrum). Wired into the live check after the head-turn challenge; mode `FACELOCK_PASSIVE_LIVENESS` = `off` | `log` (default, records score in the server log) | `enforce` (denies with `spoof_suspected`).
- **Why a heuristic and not MiniFASNet:** I could not verify the licence of the pretrained weights (PLAN.md flagged this) and have no real spoof set to validate a model, so shipping one would be an unverified security claim. The heuristic needs no download and is fully testable.
- **Why default `log`:** thresholds are tuned on synthetic data only; JPEG blocking may cause false alarms on real cameras. Calibrate with real print/phone/monitor attempts before using `enforce`. SECURITY.md states these limits.
- Tests: 3 new (natural faces pass, screen-like grids flagged, empty crop safe). Backend 40 pass + 5 skipped; ruff, tsc pass.

## 2026-12-20 — Getting-started guide
- Added `docs/GETTING_STARTED.md`: Docker and local run commands, first walk-through, how enrolment/cards/unlock/liveness work, and how to plug FaceLock into other apps. Docker steps are unverified (daemon was not running).

## 2026-12-20 — Customizable ID cards
- Every tenant (organization or personal account) now has its own **card design**: 4 templates (classic, modern, minimal, bold), 4 colours, an uploaded logo, header/title/footer text, toggles for photo, member number, expiry and org name, and an optional back side with free text. Admin page `/card-design` (nav "ID card") with a live preview; API `GET/PATCH /api/cards/design/`, `PUT/DELETE /api/cards/design/logo/`, `POST /api/cards/design/preview/`.
- **Why the preview is rendered by the server:** it runs the exact code that issues cards, so what you see is what you get, and there is no second drawing implementation in React to keep in sync. Cost: one small request per (debounced) change.
- **Why the QR is not configurable:** the QR is the credential. It is always black on its own white panel, same size and position, drawn last so nothing can cover it. A test renders wildly different designs and asserts the QR pixels are identical, plus scan tests with all-white, all-black and garish colours.
- **Why a colour cannot make text unreadable:** text colour falls back to black/white if it is too close to the background; text is shrunk or ellipsised so long names never run under the QR (a test caught this).
- **Why the logo is re-encoded and stored in the DB:** PNG/JPEG/WebP only, max 2 MB, shrunk to 400x200 and re-saved as PNG, which strips metadata and any embedded payload (an SVG would be a script risk). Database storage means no media folder to configure, back up or leak, and it is tenant-scoped like everything else.
- Changing the design affects **new** cards only; issued cards are images and are not altered. The preview QR matches no issued card, so it cannot unlock anything.
- Side fix: QR reading now tries OpenCV's Aruco detector first. In a 150-token trial it read all of them; the classic detector missed about 4% (the same on the old, undesigned card), which would have made scanning randomly fail for some real cards.
- Tests: 20 new (defaults, validation, scan checks across 4 templates x 3 colour sets, pixel-identical QR, long text, hidden fields, logo validation, preview not saved and not valid, tenant isolation, personal accounts). Backend 49 pass + 5 skipped; ruff, tsc, build pass. Layouts checked by eye on rendered samples; the designer page was built and type-checked but not clicked through in a browser.
