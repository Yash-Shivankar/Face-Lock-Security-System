import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { Notice } from "../components/Notice";
import { UnlockCapture } from "../components/UnlockCapture";
import { useAuthorizeChallengeMutation, useAuthorizeInfoQuery, useAuthorizeMutation } from "../services/api";
import { errorText } from "../utils/errors";
import { reasonText } from "../utils/format";

const TRUST_LABEL = { low: "ID card", medium: "live face", high: "ID card + live face" } as const;

// "Sign in with FaceLock": another application sent the user here. No FaceLock password:
// the face / ID card is the login. On success the browser goes back to the app with a one-time code.
export default function AuthorizePage() {
  const [search] = useSearchParams();
  const params = useMemo(() => Object.fromEntries(search.entries()), [search]);
  const { data: info, error: infoError, isLoading } = useAuthorizeInfoQuery(params);
  const [challenge] = useAuthorizeChallengeMutation();
  const [authorize, { data: result, error, isLoading: busy }] = useAuthorizeMutation();

  if (isLoading) return <p className="center">Loading…</p>;
  if (infoError || !info) {
    return (
      <div className="auth-card wide">
        <h1>Sign-in request rejected</h1>
        <Notice kind="error">{errorText(infoError) || "Invalid request"}</Notice>
        <p className="muted">The application that sent you here is not registered correctly. You were not redirected anywhere.</p>
      </div>
    );
  }

  return (
    <div className="auth-card wide">
      <p className="muted">Sign in with</p>
      <h1>FaceLock</h1>
      <p><strong>{info.application}</strong> ({info.organization}) wants to confirm it's you.</p>
      <p className="muted">Required: {TRUST_LABEL[info.required_trust]}. You will return to <code>{info.redirect_host}</code>.</p>
      <UnlockCapture
        mode={info.mode}
        busy={busy}
        submitLabel={info.mode === "card" ? "Verify card" : "Scan my face"}
        getChallenge={() => challenge(params).unwrap()}
        onSubmit={async (p) => {
          const r = await authorize({ params, ...p });
          if ("data" in r && r.data?.granted && r.data.redirect_to) window.location.assign(r.data.redirect_to);
        }}
      />
      {error && <Notice kind="error">{errorText(error)}</Notice>}
      {result && !result.granted && <Notice kind="error">Not verified: {reasonText(result.reason ?? "")}</Notice>}
      {result?.granted && <Notice kind="ok">Verified as {result.member}. Returning to the application…</Notice>}
    </div>
  );
}
