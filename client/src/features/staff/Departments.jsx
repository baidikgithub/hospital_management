import { useState } from "react";
import { DataState, Field, Notice } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";
import { useLiveData } from "../../hooks/useLiveData.js";
import { api } from "../../services/api.js";

const BLANK = { code: "", name: "", default_service_minutes: 10 };

export default function Departments() {
  const live = useLiveData(api.allDepartments, "all-departments");
  const { run, busy, error } = useAction();
  const [draft, setDraft] = useState(BLANK);
  const set = (field) => (e) => setDraft({ ...draft, [field]: e.target.value });

  const save = (id, changes) =>
    run(async () => {
      await api.updateDepartment(id, changes);
      await live.refresh();
    });

  function add(event) {
    event.preventDefault();
    run(async () => {
      await api.createDepartment({
        ...draft,
        default_service_minutes: Number(draft.default_service_minutes),
      });
      setDraft(BLANK);
      await live.refresh();
    });
  }

  return (
    <div className="page stack">
      <h1>Departments</h1>
      <Notice tone="error">{error}</Notice>
      <DataState {...live}>
        <section className="panel table-wrap">
          <table>
            <thead>
              <tr><th>Code</th><th>Name</th><th>Usual visit</th><th>Status</th><th><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody>
              {live.data?.map((d) => (
                <Row key={d.id} department={d} busy={busy} save={(changes) => save(d.id, changes)} />
              ))}
            </tbody>
          </table>
        </section>
      </DataState>

      <form className="panel stack" onSubmit={add}>
        <h2>Add a department</h2>
        <div className="form-row">
          <Field label="Code" hint="2 to 5 letters, printed on tokens. Cannot be changed later.">
            <input value={draft.code} onChange={set("code")} pattern="[A-Za-z]{2,5}" maxLength={5} required />
          </Field>
          <Field label="Name">
            <input value={draft.name} onChange={set("name")} minLength={2} maxLength={60} required />
          </Field>
          <Field label="Usual visit (minutes)" hint="Used for wait times until three visits finish that day.">
            <input type="number" min={1} max={240} value={draft.default_service_minutes} onChange={set("default_service_minutes")} required />
          </Field>
        </div>
        <button className="btn btn-primary" disabled={busy}>Add department</button>
      </form>
    </div>
  );
}

function Row({ department, busy, save }) {
  const [edit, setEdit] = useState(null);
  if (edit)
    return (
      <tr>
        <td><strong>{department.code}</strong></td>
        <td>
          <input aria-label="Name" value={edit.name} maxLength={60} onChange={(e) => setEdit({ ...edit, name: e.target.value })} />
        </td>
        <td>
          <input aria-label="Usual visit in minutes" className="input-short" type="number" min={1} max={240} value={edit.minutes} onChange={(e) => setEdit({ ...edit, minutes: e.target.value })} />
        </td>
        <td>{department.active ? "Open" : "Closed"}</td>
        <td className="cell-actions">
          <button
            type="button"
            className="btn btn-sm btn-primary"
            disabled={busy}
            onClick={async () => {
              const saved = await save({ name: edit.name, default_service_minutes: Number(edit.minutes) });
              if (saved) setEdit(null);
            }}
          >
            Save
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setEdit(null)}>Discard</button>
        </td>
      </tr>
    );
  return (
    <tr>
      <td><strong>{department.code}</strong></td>
      <td>{department.name}</td>
      <td>{department.default_service_minutes} min</td>
      <td>{department.active ? "Open" : "Closed"}</td>
      <td className="cell-actions">
        <button
          type="button"
          className="btn btn-sm"
          onClick={() => setEdit({ name: department.name, minutes: department.default_service_minutes })}
        >
          Edit
        </button>
        <button type="button" className="btn btn-sm" disabled={busy} onClick={() => save({ active: !department.active })}>
          {department.active ? "Close" : "Reopen"}
        </button>
      </td>
    </tr>
  );
}
