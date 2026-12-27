import { Link, NavLink, Outlet } from "react-router-dom";
import { useAuth } from "./auth.jsx";

export function PublicLayout() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">OPD Queue</Link>
        <nav>
          <NavLink to="/display">Live board</NavLink>
          <NavLink to="/login">Staff sign in</NavLink>
        </nav>
      </header>
      <main><Outlet /></main>
    </>
  );
}

export function StaffLayout() {
  const { user, logout } = useAuth();
  return (
    <>
      <header className="topbar topbar-staff">
        <Link to="/staff" className="brand">OPD Queue</Link>
        <nav>
          <NavLink to="/staff">Queue</NavLink>
          {user.role === "admin" && (
            <>
              <NavLink to="/admin/reports">Reports</NavLink>
              <NavLink to="/admin/departments">Departments</NavLink>
              <NavLink to="/admin/accounts">Accounts</NavLink>
            </>
          )}
        </nav>
        <span className="topbar-user">{user.full_name}</span>
        <button type="button" className="btn btn-text" onClick={logout}>Sign out</button>
      </header>
      <main><Outlet /></main>
    </>
  );
}
