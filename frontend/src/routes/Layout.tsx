import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export function Layout() {
  const { state, logout } = useAuth();
  return (
    <div className="shell">
      <header className="topbar">
        <strong>JobTrack</strong>
        <nav className="nav">
          <NavLink to="/board">Board</NavLink>
          <NavLink to="/applications">Table</NavLink>
          <NavLink to="/dashboard">Dashboard</NavLink>
          <NavLink to="/jd-match">JD match</NavLink>
          <NavLink to="/resumes">Resumes</NavLink>
        </nav>
        <span className="spacer" />
        {state.status === "authed" && <span className="muted">{state.user.email}</span>}
        <button onClick={() => void logout()}>Sign out</button>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
