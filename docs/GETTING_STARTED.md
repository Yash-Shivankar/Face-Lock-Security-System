# Getting started: run FaceLock, understand it, plug it into your apps

## 1. Run it

### Option A: Docker (PostgreSQL + nginx, one URL)
Install and **start Docker Desktop** (wait until it says "Engine running"), then in PowerShell:

```powershell
cd E:\Projects\FaceLockSecuritySystem
copy .env.docker.example .env
```
Fill in `.env` with three secrets. Generate them like this:
```powershell
python -c "import secrets;print(secrets.token_urlsafe(32))"      # use for POSTGRES_PASSWORD
python -c "import secrets;print(secrets.token_urlsafe(50))"      # use for DJANGO_SECRET_KEY
python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"   # FACELOCK_TEMPLATE_KEY (needs: pip install cryptography)
```
```powershell
docker compose up --build
```
Open **http://localhost:8080** (the first build downloads the two face models, a few minutes). Useful commands:
```powershell
docker compose logs -f backend      # watch the server (passive-liveness scores appear here)
docker compose down                 # stop, keep data
docker compose down -v              # stop and DELETE database + signing key
```
Keep `FACELOCK_TEMPLATE_KEY` safe: without it, stored face templates cannot be decrypted.
Camera access works on `localhost` or HTTPS only. Note: the Docker setup was not built on the machine where it was
written (Docker was not running), so if a step fails, send me the output of `docker compose logs`.

### Option B: local development (tested path, no Docker)
```powershell
cd backend
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver          # http://127.0.0.1:8000
```
```powershell
cd frontend
npm run dev                                          # http://localhost:5173
```
(first time only: see README for creating the venv and `scripts\download_models.py`).

## 2. First walk-through (10 minutes)
1. **Register → Organization.** You become the org admin (a *tenant*: its members, faces, cards and logs are isolated from every other organization). *Personal* accounts are the one-person version.
2. **Members → Add a member** (or import a CSV, or open the member and **Create self-enrolment link** to send them).
3. Open the member → **Enrol face**: three photos (straight, left, right). Only an encrypted numeric template is stored, never the photos.
4. **Issue ID card**: a PNG with the member's name and a signed QR code. Download or print it.
5. **Unlock** page: present the card to the camera (QR is read), then do the head-turn the screen asks for. Result: granted or denied, logged under **Activity**.
6. **Applications → Register** an app, then run `examples/sample-app` (its README has the exact steps) and click "Sign in with FaceLock" to watch another app use FaceLock as its login.

## 3. How it works
**Enrolment.** Photos → YuNet finds the face → quality gate (size, blur, light, exactly one face) → SFace turns the face into a 128-number vector (an *embedding*) → encrypted with a key (Fernet) and saved. Same person = vectors point the same way (cosine similarity).

**ID card.** The QR holds `member id + card id + expiry` signed with an HMAC, so it cannot be forged or edited. Cards can be revoked; re-issuing revokes the old card.

**Unlock.** Three modes per organization/app:
| Mode | What happens | Trust level |
|---|---|---|
| Card | QR signature + not revoked | low |
| Face | live face searched among *this organization's* members only (stricter threshold and a margin to the runner-up) | medium |
| Card + face (default, strongest) | QR identifies the person, live face must match *that* person (1:1) | high |

**Liveness (anti-photo).** The server issues a random "turn left/right" challenge (signed, 30 s, single use). The browser sends a burst of frames; the *server* measures head yaw from landmarks, so a tampered browser cannot claim "alive". A moire check for screen replays runs too (log-only by default). Limits (deepfakes, camera injection, prints) are listed honestly in `docs/SECURITY.md`.

**Multi-tenancy.** Every query goes through repositories scoped to the organization, and tests prove one tenant cannot see or touch another's members, cards, apps or faces.

**Code layout.** Backend: Django apps, each split into `routes → controllers → services → repositories` (+ `models`, `serializers`, `utils`, `tests`). Frontend: React + Redux Toolkit; every API call lives once in `src/services/api.ts`.

## 4. Use FaceLock as the login/gate for another application
FaceLock is an **OpenID Connect provider**: any app that supports "Sign in with Google" can use it.

**Step 1: register the app** (FaceLock → Applications): name, redirect URL (e.g. `http://localhost:4000/callback`), server-side or browser app, required unlock mode and minimum trust. You get a **client ID** and a **client secret** (shown once).

**Step 2: configure the app** with the discovery URL `http://localhost:8080/.well-known/openid-configuration` (Docker) or `http://127.0.0.1:8000/...` (local) plus client ID/secret. Examples:
- Python/Django: `authlib` or `mozilla-django-oidc`; Node: `openid-client` or `next-auth`; Spring: `issuer-uri`; ASP.NET: `AddOpenIdConnect`.
- Minimal flow if you write it by hand (this is what `examples/sample-app/app.py` does):
  1. Redirect the browser to `{ISSUER}/oidc/authorize?client_id=…&redirect_uri=…&response_type=code&scope=openid%20profile&state=…&nonce=…&code_challenge=…` (PKCE).
  2. FaceLock shows its scan screen, then sends the user back to your `redirect_uri?code=…&state=…`.
  3. Your server POSTs the code to `{ISSUER}/oidc/token` (with client credentials) and gets an **ID token** (signed JWT).
  4. Verify the token with `{ISSUER}/oidc/jwks.json`; use `sub` as the user id; read `name`, `org`, `acr` (trust), `amr` (face/card/liveness).

**Step-up for dangerous actions** (approve payment, export data, open a patient record): send the user through authorize again with `acr_values=high`; FaceLock then demands card **and** live face. Check the returned `acr` is `high`.

**Apps you cannot edit** (legacy, third-party): put nginx/Traefik/Caddy in front and use forward-auth against `GET /gate/check` (recipe in `docs/INTEGRATION.md`). A `200` lets the request through and adds `X-FaceLock-Sub/-Org/-Trust` headers.

**Server-side token check:** `POST /oidc/introspect` (client credentials + `token=`) returns `{"active": true, ...}` or `false`.

Full details and security properties: `docs/INTEGRATION.md`. A runnable example with no passwords: `examples/sample-app`.

## 5. Not yet verified (be aware)
Docker image build/run, a live PostgreSQL run, a real webcam unlock in a browser, and tuning the passive spoof check on real print/phone attempts. Everything else is covered by automated tests (40 passing).
