import { NavLink } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";

export default function Nav() {
  const { user, logout } = useAuth();

  return (
    <nav className="nav-bar">
      <span className="nav-brand">Credit Intelligence</span>
      <div className="nav-links">
        <NavLink to="/assess">Assess</NavLink>
        <NavLink to="/audit">Audit Log</NavLink>
        {(user.role === "compliance" || user.role === "admin") && (
          <NavLink to="/compliance">Compliance</NavLink>
        )}
        <NavLink to="/assistant">Policy Assistant</NavLink>
      </div>
      <div className="nav-user">
        <span>
          {user.username} ({user.role})
        </span>
        <button className="secondary" onClick={logout}>
          Log out
        </button>
      </div>
    </nav>
  );
}
