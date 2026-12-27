import { useState } from "react";
import { useAuth } from "../../app/auth.jsx";
import { DataState, Field, Notice } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";
import { useLiveData } from "../../hooks/useLiveData.js";
import { api } from "../../services/api.js";

const BLANK = { username: "", full_name: "", password: "", role: "staff", department_id: "" };
const toId = (value) => (value === "" ? null : Number(value));

export default function Accounts() {
  const { user } = useAuth();
  const users = useLiveData(api.users, "users");
  const departments = useLiveData(api.allDepartments, "all-departments");
  const { run, busy, error } = useAction();
  const [draft, setDraft] = useState(BLANK);
  const [saved, setSaved] = useState("");
  const set = (field) => (e) => setDraft({ ...draft, [field]: e.target.value });

  const change = (request, message) => {
    setSaved("");
    return run(async () => {
      await request();
      setSaved(message);
      await users.refresh();
    });
  };

  function add(event) {
    event.preventDefault();
    change(async () => {
      await api.createUser({ ...draft, department_id: toId(draft.department_id) });
      setDraft(BLANK);
    }, `Account created for ${draft.full_name}.`);
  }

  const options = (
    <>
      <option value="">Any department</option>
      {departments.data?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
    </>
  );

  return (
    <div className="page stack">
      <h1>Accounts</h1>
      <Notice tone="error">{error}</Notice>
      <Notice>{saved}</Notice>
      <DataState {...users}>
        <section className="panel table-wrap">
          <table>
            <thead>
              <tr><th>Name</th><th>Username</th><th>Role</th><th>Department</th><th>Status</th><th><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody>
              {users.data?.map((u) => (
                <tr key={u.id}>
                  <td>{u.full_name}</td>
                  <td>{u.username}</td>
                  <td>{u.role === "admin" ? "Admin" : "Staff"}</td>
                  <td>
                    {u.role === "admin" ? "All" : (
                      <select
                        aria-label={`Department for ${u.full_name}`}
                        value={u.department_id ?? ""}
                        disabled={busy}
                        onChange={(e) => change(
                          () => api.updateUser(u.id, { department_id: toId(e.target.value) }),
                          `Department updated for ${u.full_name}.`,
                        )}
                      >
                        {options}
                      </select>
                    )}
                  </td>
                  <td>{u.active ? "Active" : "Disabled"}</td>
                  <td className="cell-actions">
                    <PasswordReset
                      busy={busy}
                      onSave={(password) => change(
                        () => api.updateUser(u.id, { password }),
                        `Password changed for ${u.full_name}. They need to sign in again.`,
                      )}
                    />
                    {u.id !== user.id && (
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={busy}
                        onClick={() => change(
                          () => api.updateUser(u.id, { active: !u.active }),
                          `${u.full_name} is ${u.active ? "disabled" : "active again"}.`,
                        )}
                      >
                        {u.active ? "Disable" : "Enable"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </DataState>

      <form className="panel stack" onSubmit={add} autoComplete="off">
        <h2>Add an account</h2>
        <div className="form-row">
          <Field label="Full name">
            <input value={draft.full_name} onChange={set("full_name")} maxLength={80} required />
          </Field>
          <Field label="Username">
            <input value={draft.username} onChange={set("username")} minLength={3} maxLength={40} pattern="[A-Za-z0-9._\-]+" autoCapitalize="none" required />
          </Field>
          <Field label="Password" hint="At least 8 characters.">
            <input type="password" value={draft.password} onChange={set("password")} minLength={8} autoComplete="new-password" required />
          </Field>
          <Field label="Role">
            <select value={draft.role} onChange={(e) => setDraft({ ...draft, role: e.target.value, department_id: "" })}>
              <option value="staff">Staff</option>
              <option value="admin">Admin</option>
            </select>
          </Field>
          {draft.role === "staff" && (
            <Field label="Department">
              <select value={draft.department_id} onChange={set("department_id")}>{options}</select>
            </Field>
          )}
        </div>
        <button className="btn btn-primary" disabled={busy}>Add account</button>
      </form>
    </div>
  );
}

function PasswordReset({ busy, onSave }) {
  const [password, setPassword] = useState(null);
  if (password === null)
    return <button type="button" className="btn btn-sm" onClick={() => setPassword("")}>Set password</button>;
  return (
    <form
      className="inline-form"
      onSubmit={async (event) => {
        event.preventDefault();
        if (await onSave(password)) setPassword(null);
      }}
    >
      <input
        type="password"
        aria-label="New password, at least 8 characters"
        placeholder="New password"
        autoComplete="new-password"
        minLength={8}
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoFocus
        required
      />
      <button className="btn btn-sm btn-primary" disabled={busy}>Save</button>
    </form>
  );
}
