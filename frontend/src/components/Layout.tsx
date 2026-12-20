import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { signOut, useAppSelector } from "../store";

export function Layout() {
  const user = useAppSelector((s) => s.auth.user);
  const nav = useNavigate();
  const personal = user?.account_type === "personal";
  const admin = user?.role === "admin";
  const link = ({ isActive }: { isActive: boolean }) => (isActive ? "active" : "");
  return (
    <>
      <header className="topbar">
        <strong className="brand">FaceLock</strong>
        <nav>
          <NavLink to="/" end className={link}>Dashboard</NavLink>
          <NavLink to="/scan" className={link}>Unlock</NavLink>
          {personal ? <NavLink to="/me" className={link}>My account</NavLink> : <NavLink to="/members" className={link}>Members</NavLink>}
          {admin && <NavLink to="/events" className={link}>Activity</NavLink>}
          {admin && <NavLink to="/applications" className={link}>Applications</NavLink>}
          {admin && <NavLink to="/card-design" className={link}>ID card</NavLink>}
          {admin && <NavLink to="/settings" className={link}>Settings</NavLink>}
        </nav>
        <span className="spacer" />
        <span className="who">{user?.organization_name} <em className="badge">{personal ? "Personal" : "Organization"}</em></span>
        <button className="ghost" onClick={() => { signOut(); nav("/login"); }}>Sign out</button>
      </header>
      <main className="page"><Outlet /></main>
    </>
  );
}
