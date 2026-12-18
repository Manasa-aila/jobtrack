import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export function ProtectedRoute() {
  const { state } = useAuth();
  if (state.status === "loading") return <p className="center muted">Loading…</p>;
  if (state.status === "anon") return <Navigate to="/login" replace />;
  return <Outlet />;
}
