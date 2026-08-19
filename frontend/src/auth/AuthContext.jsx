import { createContext, useContext, useState } from "react";
import client from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const stored = localStorage.getItem("ps2_user");
    return stored ? JSON.parse(stored) : null;
  });

  //creditworthiness-eval
  async function login(username, password) {
    const { data } = await client.post("/auth/login", { username, password });
    localStorage.setItem("ps2_token", data.access_token);
    const userInfo = { username: data.username, role: data.role };
    localStorage.setItem("ps2_user", JSON.stringify(userInfo));
    setUser(userInfo);
    return userInfo;
  }

  function logout() {
    localStorage.removeItem("ps2_token");
    localStorage.removeItem("ps2_user");
    setUser(null);
  }

  return <AuthContext.Provider value={{ user, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
