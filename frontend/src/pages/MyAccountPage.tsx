import { Navigate } from "react-router-dom";
import { MemberPanel } from "../components/MemberPanel";
import { useAppSelector } from "../store";

export default function MyAccountPage() {
  const memberId = useAppSelector((s) => s.auth.user?.member_id);
  if (!memberId) return <Navigate to="/" replace />;
  return (
    <section>
      <h2>My face and ID card</h2>
      <p className="muted">Personal account: enrol your face once, then print or save your ID card. You can delete your face data at any time.</p>
      <MemberPanel memberId={memberId} />
    </section>
  );
}
