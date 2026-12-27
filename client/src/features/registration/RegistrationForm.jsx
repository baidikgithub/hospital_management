import { useState } from "react";
import { DataState, Field, Notice } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";
import { useLiveData } from "../../hooks/useLiveData.js";
import { api } from "../../services/api.js";
import { peopleText, waitText } from "../../utils/format.js";

export default function RegistrationForm({ source, onRegistered }) {
  const queues = useLiveData(api.queues, "queues");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [departmentId, setDepartmentId] = useState(null);
  const { run, busy, error, setError } = useAction();

  function submit(event) {
    event.preventDefault();
    if (!departmentId) return setError("Choose a department.");
    run(async () => {
      onRegistered(await api.register({ name, phone, department_id: departmentId, source }));
    });
  }

  return (
    <form className="stack" onSubmit={submit}>
      <div className="group">
        <Field label="Patient’s name">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoComplete={source === "kiosk" ? "off" : "name"}
            minLength={2}
            maxLength={80}
            required
          />
        </Field>
        <Field label="Phone number">
          <input
            type="tel"
            inputMode="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            autoComplete={source === "kiosk" ? "off" : "tel"}
            maxLength={25}
            required
          />
        </Field>
      </div>

      <fieldset>
        <legend className="field-label">Department</legend>
        <DataState {...queues}>
          {queues.data?.length === 0 && (
            <p className="muted">No department is taking patients right now.</p>
          )}
          <div className="choices group">
            {queues.data?.map((queue) => (
              <label key={queue.department.id} className="choice">
                <input
                  type="radio"
                  name="department"
                  checked={departmentId === queue.department.id}
                  onChange={() => {
                    setDepartmentId(queue.department.id);
                    setError("");
                  }}
                />
                <span className="choice-name">{queue.department.name}</span>
                <span className="choice-meta">
                  {queue.waiting_count > 0 && `${peopleText(queue.waiting_count)} waiting. `}
                  {waitText(queue.estimated_wait_minutes)}
                </span>
              </label>
            ))}
          </div>
        </DataState>
      </fieldset>

      <Notice tone="error">{error}</Notice>
      <button className="btn btn-primary btn-lg" disabled={busy}>
        {busy ? "Getting your token…" : "Get token"}
      </button>
    </form>
  );
}
