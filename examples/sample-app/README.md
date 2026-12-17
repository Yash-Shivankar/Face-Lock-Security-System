# Sample App (protected by FaceLock)

A neutral stand-in for *any* application. It has no passwords: users sign in with their face / ID card
through FaceLock, and a "sensitive action" asks for a fresh, stronger check (step-up).

1. Start FaceLock (backend on :8000, frontend on :5173).
2. In FaceLock, sign in as an organization admin, open **Applications**, register
   `Sample App` with redirect URL `http://127.0.0.1:4000/callback`. Copy the client ID and secret.
3. Run (uses the backend's virtualenv for PyJWT):
   ```powershell
   $env:CLIENT_ID="fl_..."; $env:CLIENT_SECRET="..."
   ..\..\backend\.venv\Scripts\python app.py
   ```
4. Open http://127.0.0.1:4000 and click **Sign in with FaceLock**.

See `docs/INTEGRATION.md` for plugging FaceLock into your own app in any language.
