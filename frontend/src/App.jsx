import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth/AuthContext.jsx";
import Nav from "./components/Nav.jsx";
import SyntheticBanner from "./components/SyntheticBanner.jsx";
import AssessPage from "./pages/AssessPage.jsx";
import AssistantPage from "./pages/AssistantPage.jsx";
import AuditPage from "./pages/AuditPage.jsx";
import CompliancePage from "./pages/CompliancePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";

function ProtectedRoute({ children, roles }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/assess" replace />;
  return children;
}

export default function App() {
  const { user } = useAuth();

  return (
    <div className="app-shell">
      <SyntheticBanner />
      {user && <Nav />}
      <main className="app-main">
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/assess"
            element={
              <ProtectedRoute>
                <AssessPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/audit"
            element={
              <ProtectedRoute>
                <AuditPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/compliance"
            element={
              <ProtectedRoute roles={["compliance", "admin"]}>
                <CompliancePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assistant"
            element={
              <ProtectedRoute>
                <AssistantPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to={user ? "/assess" : "/login"} replace />} />
        </Routes>
      </main>
    </div>
  );
}
