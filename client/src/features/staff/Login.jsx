import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../../app/auth.jsx";
import { Field, Notice } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";

export default function Login() {
  const { user, login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const { run, busy, error } = useAction();
  if (user) return <Navigate to={user.role === "admin" ? "/admin/reports" : "/staff"} replace />;

  return (
    <form
      className="page stack"
      onSubmit={(event) => {
        event.preventDefault();
        run(() => login(username, password));
      }}
    >
      <h1>Staff sign-in</h1>
      <div className="group">
        <Field label="Username">
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            required
          />
        </Field>
        <Field label="Password">
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </Field>
      </div>
      <Notice tone="error">{error}</Notice>
      <button className="btn btn-primary btn-lg" disabled={busy}>Sign in</button>
    </form>
  );
}
