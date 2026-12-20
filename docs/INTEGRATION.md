# Plugging FaceLock into any application

FaceLock is a standard **OpenID Connect (OIDC) provider**. Any app, in any language, that can do
"Sign in with Google" can do "Sign in with FaceLock": the login is a live face scan and/or an ID-card
scan instead of a password. Nothing in FaceLock is specific to one app.

## 1. Register the app
FaceLock → **Applications** → *Register an application* (organization admins).

| Setting | Meaning |
|---|---|
| Redirect URL(s) | Where FaceLock sends the user back. Must match exactly. `https` required (plain `http` only for localhost). |
| Type | **Server-side** apps get a client secret (shown once, stored only as a hash). **Browser / mobile** apps have no secret and must use PKCE. |
| Unlock method | Inherit the organization's mode, or require face / card / card + face. The stricter of app and organization always wins. |
| Minimum trust | `low` = card, `medium` = live face, `high` = card + live face. |
| Who may access | All members, or a chosen list (API: `allow_all_members=false`, `allowed_member_ids`). |

## 2. Configure your app's OIDC library
| | |
|---|---|
| Discovery | `{ISSUER}/.well-known/openid-configuration` |
| Authorize | `{ISSUER}/oidc/authorize` |
| Token | `{ISSUER}/oidc/token` (client_secret_basic, client_secret_post, or none + PKCE) |
| UserInfo | `{ISSUER}/oidc/userinfo` |
| Keys (JWKS) | `{ISSUER}/oidc/jwks.json` (RS256) |
| Scopes | `openid profile email` |

Most frameworks need only the discovery URL, client ID and secret:
- **Django**: `mozilla-django-oidc` or `authlib`
- **Node / Express**: `openid-client`, or `next-auth` with a custom OIDC provider
- **Spring Boot**: `spring-boot-starter-oauth2-client` with `issuer-uri`
- **ASP.NET**: `AddOpenIdConnect(...)`
- **Reverse proxy for apps you cannot change**: `oauth2-proxy` with `--provider=oidc --oidc-issuer-url={ISSUER}`

## 3. What your app receives
ID token claims: `sub` (stable opaque member id; use this as the user key), `name`, `member_no`,
`email` (with the email scope), `org`, `org_name`, `acr` (trust level reached: low / medium / high),
`amr` (how: `face`, `card`, `liveness`), `auth_time`, `nonce`.

Always verify the ID token signature with the JWKS, plus `iss`, `aud` = your client ID, `exp` and your `nonce`.

## 4. Step-up for sensitive actions
Before a risky action (export data, approve a payment, delete records), send the user through authorize
again with `acr_values=high`. FaceLock then demands ID card **and** a fresh live face, whatever the
app's normal setting. Check that the returned `acr` is `high` and `sub` is the same user.
Every authorize is a fresh scan; FaceLock keeps no login session, so a walked-away browser cannot be reused.

## 5. Security properties
- Redirect URL checked before anything is shown, so FaceLock is never an open redirect.
- One-time codes: valid 60 s, stored only as SHA-256 hashes, second use rejected.
- PKCE (S256) required for public apps and supported for all.
- Tenant isolation: an app only ever matches members of its own organization.
- Every attempt (granted or denied, with reason and app name) goes to the organization's access log.

## Working example
`examples/sample-app/`: a ~150-line Python app with no passwords, including the step-up flow.


## Protecting an app you cannot edit (reverse-proxy gate)
Put FaceLock in front of the app with your proxy's forward-auth feature. The proxy sends each request's
`Authorization: Bearer <FaceLock access token>` (or `facelock_token` cookie) to `GET /gate/check`;
`200` lets it through and adds `X-FaceLock-Sub / -Org / -Trust` headers, `401` means "not unlocked", `403` means
"unlocked but trust too low". Add `?min_trust=high` to demand card + live face for that route.

nginx:
```nginx
location / {
    auth_request /_facelock;
    auth_request_set $fl_sub $upstream_http_x_facelock_sub;
    proxy_set_header X-User $fl_sub;
    proxy_pass http://your-app;
}
location = /_facelock {
    internal;
    proxy_pass https://facelock.example.com/gate/check?min_trust=medium;
    proxy_pass_request_body off;
    proxy_set_header Content-Length "";
}
error_page 401 = @signin;
location @signin { return 302 https://facelock.example.com/oidc/authorize?client_id=...&redirect_uri=...; }
```

## Token introspection (revocation-aware check from your server)
`POST /oidc/introspect` with HTTP Basic client credentials and `token=<access token>` returns `{"active": true, ...}`
or `{"active": false}` (RFC 7662). Tokens issued to other applications always report inactive.
