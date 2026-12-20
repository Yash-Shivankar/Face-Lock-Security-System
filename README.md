# FaceLock

Unlock security with your **face + ID card**. A modern rebuild of a college mini-project (QR ID card + face match) into a
multi-account web app: **personal** accounts for one person, and **organization** accounts that enrol members and issue
each of them an organization ID card.

- **Backend:** Django 5 + Django REST Framework (JWT). Layers per app: `routes → controllers → services → repositories`, plus `utils`.
- **Face engine:** OpenCV YuNet (detect) + SFace (recognise) on ONNX, permissive licences, CPU only, no dlib/CMake.
- **Liveness:** server-verified random head-turn challenge (single-use, signed, expiring).
- **ID cards:** branded PNG with an HMAC-signed QR (revocable, expiring).
- **Frontend:** React 19 + TypeScript + Vite + **Redux Toolkit**. One centralized API store (`src/services/api.ts`, RTK Query) declares every backend call; auth lives in a Redux slice (`src/store`). Folders: `pages / components / services / store / hooks / utils`.
- **Docs:** [PLAN.md](PLAN.md) (why), [HISTORY.md](HISTORY.md) (what changed), [docs/SECURITY.md](docs/SECURITY.md) (honest limits).

## FaceLock for any application
Register any app under **Applications** and it can use FaceLock as its login ("Sign in with FaceLock", standard OpenID Connect), or demand a fresh card + face check before sensitive actions. See `docs/INTEGRATION.md` and the runnable `examples/sample-app`.

## Run it (Windows / PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements\dev.txt
.\.venv\Scripts\python ..\scripts\download_models.py      # fetches the two ONNX models (~37 MB)
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py runserver                 # http://127.0.0.1:8000
```
```powershell
cd frontend
npm install
npm run dev                                                 # http://localhost:5173 (proxies /api to Django)
```
Open http://localhost:5173, choose **Register → Personal** or **Organization**, enrol a face, issue a card, then open **Unlock**.

## Run it with Docker (PostgreSQL + nginx, one origin)
```powershell
copy .env.docker.example .env      # then fill POSTGRES_PASSWORD, DJANGO_SECRET_KEY, FACELOCK_TEMPLATE_KEY
docker compose up --build          # http://localhost:8080
```
The web container serves the React app and proxies `/api`, `/oidc`, `/gate` to Django (gunicorn) on PostgreSQL. The OIDC
signing key lives in a named volume so tokens survive restarts. Camera access needs `localhost` or HTTPS.

## Tests
```powershell
cd backend ; .\.venv\Scripts\python -m pytest
# optional real-photo pipeline test (photos stay outside the repo):
$env:FACELOCK_SAMPLE_DIR = "path\to\photos" ; .\.venv\Scripts\python -m pytest
cd ..\frontend ; npm run build
```
Calibrate the match threshold on your own photos: `backend\.venv\Scripts\python scripts\evaluate.py <folder-of-people>`.

## Account types
| | Personal | Organization |
|---|---|---|
| Who | one person | company, college, clinic |
| Sign-up | self-service | organization registers, admin enrols members |
| Card | personal ID card | organization-branded card per member |
| Isolation | one-person tenant | tenant per organization |

## Roadmap
v1 (this repo): accounts, enrolment, cards, face + card unlock, liveness, activity + audit log.
v2 (done): member CSV import, self-enrolment links. v3: **FaceLock as a gate for other apps** (done: OIDC redirect, reverse-proxy forward-auth, token introspection;
verify API/SDK, per-app policies, trust levels in tokens) and a passive anti-spoofing model. See PLAN.md.
