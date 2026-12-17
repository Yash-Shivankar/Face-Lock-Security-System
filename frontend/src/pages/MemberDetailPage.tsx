import { Link, useNavigate, useParams } from "react-router-dom";
import { MemberPanel } from "../components/MemberPanel";
import { useDeleteMemberMutation } from "../services/api";
import { useAppSelector } from "../store";

export default function MemberDetailPage() {
  const memberId = Number(useParams().id);
  const admin = useAppSelector((s) => s.auth.user?.role === "admin");
  const [deleteMember] = useDeleteMemberMutation();
  const nav = useNavigate();
  return (
    <section>
      <p><Link to="/members">← Members</Link></p>
      <MemberPanel memberId={memberId} />
      {admin && (
        <button className="danger" onClick={async () => {
          if (confirm("Delete this member, their face data and cards permanently?") && "data" in (await deleteMember(memberId))) nav("/members");
        }}>Delete member</button>
      )}
    </section>
  );
}
