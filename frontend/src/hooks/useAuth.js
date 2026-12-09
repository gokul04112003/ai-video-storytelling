import { useEffect, useState } from "react";
import { api, getStoredToken, setStoredToken } from "../services/api";

export function useAuth() {
  const [user, setUser] = useState(null);
  const [initializing, setInitializing] = useState(true);
  const [authError, setAuthError] = useState("");

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setInitializing(false);
      return;
    }
    api
      .me()
      .then((profile) => setUser(profile))
      .catch(() => setStoredToken(""))
      .finally(() => setInitializing(false));
  }, []);

  async function login(email, password) {
    setAuthError("");
    try {
      const data = await api.login({ email, password });
      setStoredToken(data.access_token);
      setUser(data.user);
      return true;
    } catch (err) {
      setAuthError(err.message);
      return false;
    }
  }

  async function register(full_name, email, password, role = "creator") {
    setAuthError("");
    try {
      const data = await api.register({ full_name, email, password, role });
      setStoredToken(data.access_token);
      setUser(data.user);
      return true;
    } catch (err) {
      setAuthError(err.message);
      return false;
    }
  }

  function logout() {
    setStoredToken("");
    setUser(null);
  }

  return { user, initializing, authError, login, register, logout };
}
