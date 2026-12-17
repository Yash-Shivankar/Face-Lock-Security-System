import { Notice } from "../components/Notice";
import { UnlockCapture } from "../components/UnlockCapture";
import { useGetOrganizationQuery, useStartChallengeMutation, useVerifyMutation } from "../services/api";
import { errorText } from "../utils/errors";
import { reasonText } from "../utils/format";

const MODE_LABEL = { both: "ID card + face (strongest)", face: "Face only", card: "ID card only" } as const;

export default function ScanPage() {
  const { data: org } = useGetOrganizationQuery();
  const [startChallenge] = useStartChallengeMutation();
  const [verify, { data: result, error, isLoading, reset }] = useVerifyMutation();
  if (!org) return <p>Loading…</p>;
  return (
    <section>
      <h2>Unlock station</h2>
      <p className="muted">Mode: <strong>{MODE_LABEL[org.unlock_mode]}</strong></p>
      <UnlockCapture
        mode={org.unlock_mode}
        busy={isLoading}
        getChallenge={() => startChallenge().unwrap()}
        onSubmit={async (p) => { reset(); await verify(p); }}
      />
      {error && <Notice kind="error">{errorText(error)}</Notice>}
      {result && (
        <Notice kind={result.granted ? "ok" : "error"}>
          {result.granted
            ? <>Access granted: <strong>{result.member?.full_name}</strong> (#{result.member?.member_no}) · trust level <strong>{result.trust}</strong></>
            : <>Access denied: {reasonText(result.reason)}</>}
        </Notice>
      )}
    </section>
  );
}
