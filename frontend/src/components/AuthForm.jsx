import { useState } from "react";

export function AuthForm({ onLogin, onRegister, error }) {
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("creator@storystudio.ai");
  const [password, setPassword] = useState("creator123");
  const [role, setRole] = useState("creator");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    if (mode === "login") {
      await onLogin(email, password);
    } else {
      await onRegister(fullName, email, password, role);
    }
    setSubmitting(false);
  }

  function fillDemo(type) {
    setMode("login");
    if (type === "admin") {
      setEmail("admin@storystudio.ai");
      setPassword("admin123");
    } else {
      setEmail("creator@storystudio.ai");
      setPassword("creator123");
    }
  }

  return (
    <div className="auth-card card card-elevated">
      <div style={{ marginBottom: "1rem" }}>
        <h2 style={{ margin: "0 0 0.25rem", fontSize: "1.45rem" }}>
          {mode === "login" ? "Enter Director Workspace" : "Create Studio Account"}
        </h2>
        <p className="muted" style={{ margin: 0, fontSize: "0.88rem" }}>
          {mode === "login"
            ? "Sign in with your studio credentials or launch a demo session below."
            : "Set up a creator or admin account to manage AI video projects."}
        </p>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <form onSubmit={handleSubmit}>
        {mode === "register" && (
          <div className="field">
            <label htmlFor="auth-name">Full Name</label>
            <input
              id="auth-name"
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Alex Rivera"
            />
          </div>
        )}

        <div className="field">
          <label htmlFor="auth-email">Studio Email</label>
          <input
            id="auth-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@studio.ai"
          />
        </div>

        <div className="field">
          <label htmlFor="auth-password">Password</label>
          <input
            id="auth-password"
            type="password"
            required
            minLength={6}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        {mode === "register" && (
          <div className="field">
            <label htmlFor="auth-role">Account Role</label>
            <select id="auth-role" value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="creator">Creator</option>
              <option value="admin">Admin</option>
            </select>
          </div>
        )}

        <button className="btn btn-primary full-width" type="submit" disabled={submitting}>
          {submitting ? "Authenticating..." : mode === "login" ? "Launch Studio" : "Create Account"}
        </button>
      </form>

      <div className="demo-row">
        <span className="muted" style={{ fontSize: "0.78rem" }}>Quick Access:</span>
        <div style={{ display: "flex", gap: "0.45rem" }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => fillDemo("creator")}>
            Demo Creator
          </button>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => fillDemo("admin")}>
            Demo Admin
          </button>
        </div>
      </div>

      <div style={{ marginTop: "1rem", textAlign: "center", fontSize: "0.86rem" }}>
        <button
          type="button"
          className="link-btn"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
        >
          {mode === "login" ? "New to StoryForge? Create an account" : "Already registered? Sign in"}
        </button>
      </div>
    </div>
  );
}
