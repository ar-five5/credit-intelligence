import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";

const DEMO_USERS = [
  { username: "officer1", password: "Officer@123", label: "Loan Officer" },
  { username: "compliance1", password: "Compliance@123", label: "Compliance Officer" },
  { username: "admin1", password: "Admin@123", label: "Admin" },
];

export default function LoginPage() {
  const [username, setUsername] = useState("officer1");
  const [password, setPassword] = useState("Officer@123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      navigate("/assess");
    } catch (err) {
      setError(err?.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="centered-page">
      <form className="card login-card" onSubmit={handleSubmit}>
        <h1>Credit Intelligence</h1>
        <p className="muted">AI-powered credit risk assessment. Synthetic demo — sign in with a seeded role.</p>

        <label>
          Username
          <input value={username} onChange={(e) => setUsername(e.target.value)} required />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>

        {error && <p className="error-text">{error}</p>}

        <button type="submit" disabled={loading}>
          {loading ? "Signing in..." : "Sign in"}
        </button>

        <div className="demo-users">
          <p className="muted">Quick fill (synthetic demo accounts):</p>
          {DEMO_USERS.map((demoUser) => (
            <button
              type="button"
              key={demoUser.username}
              className="link-button"
              onClick={() => {
                setUsername(demoUser.username);
                setPassword(demoUser.password);
              }}
            >
              {demoUser.label} ({demoUser.username})
            </button>
          ))}
        </div>
      </form>
    </div>
  );
}
