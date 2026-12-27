import { Alert, Button, PasswordInput, TextInput } from "@mantine/core";
import { ArrowLeft, CircleAlert, Lock, User } from "lucide-react";
import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../../app/auth.jsx";
import photo from "../../assets/staff-sign-in.jpg";
import { useAction } from "../../hooks/useAction.js";

/** One sign-in for everyone: the account's role decides which page opens. */
export default function Login() {
  const { user, login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const { run, busy, error } = useAction();
  if (user) return <Navigate to={user.role === "admin" ? "/admin/reports" : "/staff"} replace />;

  return (
    <main className="auth">
      <div className="auth-photo"><img src={photo} alt="" /></div>
      <form
        className="auth-form"
        onSubmit={(event) => {
          event.preventDefault();
          run(() => login(username, password));
        }}
      >
        <Link to="/" className="auth-home"><ArrowLeft size={16} /> OPD Queue home</Link>
        <h1>Staff sign in</h1>
        <TextInput
          label="Username"
          leftSection={<User size={18} />}
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
          autoCapitalize="none"
          maxLength={40}
          required
          withAsterisk={false}
        />
        <PasswordInput
          label="Password"
          leftSection={<Lock size={18} />}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          maxLength={128}
          required
          withAsterisk={false}
        />
        {error && <Alert color="red" icon={<CircleAlert />}>{error}</Alert>}
        <Button type="submit" fullWidth loading={busy}>Sign in</Button>
        <p className="muted small">Need an account? Ask your administrator.</p>
      </form>
    </main>
  );
}
