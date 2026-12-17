import { Navigate } from "react-router-dom";
import { useMeQuery } from "../services/api";
import { useAppSelector } from "../store";

// Loads the signed-in user once (cached by RTK Query); anonymous visitors go to /login.
export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const access = useAppSelector((s) => s.auth.access);
  const user = useAppSelector((s) => s.auth.user);
  const { isLoading, isError } = useMeQuery(undefined, { skip: !access });
  if (!access || isError) return <Navigate to="/login" replace />;
  if (isLoading || !user) return <p className="center">Loading…</p>;
  return <>{children}</>;
}
