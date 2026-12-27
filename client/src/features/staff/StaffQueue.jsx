import { useEffect, useState } from "react";
import { useAuth } from "../../app/auth.jsx";
import { ConfirmButton, DataState, Field, Notice, TokenPlate } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";
import { useLiveData } from "../../hooks/useLiveData.js";
import { useNow } from "../../hooks/useNow.js";
import { api } from "../../services/api.js";
import { elapsed, timeText, waitText } from "../../utils/format.js";

const DESK_KEY = "opd.desk"; // which department and counter this computer serves

function savedDesk() {
  try {
    return JSON.parse(localStorage.getItem(DESK_KEY)) ?? {};
  } catch {
    return {};
  }
}

export default function StaffQueue() {
  const { user } = useAuth();
  const isAdmin = user.role === "admin";
  // Admins also see closed departments, so a queue can be finished after closing.
  const departments = useLiveData(isAdmin ? api.allDepartments : api.departments, "departments");
  const [desk, setDesk] = useState(() => ({ counter: "1", ...savedDesk() }));
  useEffect(() => localStorage.setItem(DESK_KEY, JSON.stringify(desk)), [desk]);

  const list = departments.data ?? [];
  const assigned = isAdmin ? null : user.department_id;
  const departmentId =
    assigned ?? (list.some((d) => d.id === desk.departmentId) ? desk.departmentId : list[0]?.id);

  return (
    <div className="page">
      <div className="desk">
        {!assigned && (
          <Field label="Department">
            <select
              value={departmentId ?? ""}
              onChange={(e) => setDesk({ ...desk, departmentId: Number(e.target.value) })}
            >
              {list.map((d) => (
                <option key={d.id} value={d.id}>{d.name}{d.active ? "" : " (closed)"}</option>
              ))}
            </select>
          </Field>
        )}
        <Field label="Your counter">
          <input
            className="input-short"
            value={desk.counter}
            maxLength={20}
            onChange={(e) => setDesk({ ...desk, counter: e.target.value })}
          />
        </Field>
      </div>
      {departmentId ? (
        <Queue key={departmentId} departmentId={departmentId} counter={desk.counter.trim().toUpperCase()} />
      ) : (
        <DataState {...departments}><p>No departments yet.</p></DataState>
      )}
    </div>
  );
}

function Queue({ departmentId, counter }) {
  const live = useLiveData(() => api.staffQueue(departmentId), departmentId, departmentId);
  const { run, busy, error } = useAction();
  const queue = live.data;

  const perform = (request) =>
    run(async () => {
      try {
        await request();
      } finally {
        await live.refresh(); // a conflict means this screen was behind
      }
    });
  const act = (token, action) => perform(() => api.staffAction(departmentId, token.id, action));

  const mine = queue?.at_counter.find((t) => t.counter === counter);
  const others = queue?.at_counter.filter((t) => t !== mine) ?? [];

  return (
    <DataState {...live}>
      {queue && (
        <>
          <h1>{queue.department.name}</h1>
          <Notice tone="error">{error}</Notice>
          <div className="staff-grid">
            <section className="panel current">
              <h2>Counter {counter || "–"}</h2>
              {mine ? (
                <Current token={mine} busy={busy} act={act} />
              ) : (
                <>
                  <p className="muted">
                    {queue.waiting.length
                      ? `${queue.waiting[0].label} is next.`
                      : "Nobody is waiting. New tokens appear here by themselves."}
                  </p>
                  <button
                    type="button"
                    className="btn btn-primary btn-lg"
                    disabled={busy || !counter || queue.waiting.length === 0}
                    onClick={() => perform(() => api.callNext(departmentId, counter))}
                  >
                    Call next
                  </button>
                </>
              )}
              <p className="muted small">
                {queue.completed_count} seen today. Visits take about {queue.average_service_minutes} min.
              </p>
              {others.length > 0 && (
                <>
                  <h3>Other counters</h3>
                  <ul className="plain-list">
                    {others.map((t) => (
                      <li key={t.id}>
                        <strong>{t.label}</strong> at counter {t.counter}, {t.status}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>

            <div className="stack">
              <section className="panel">
                <h2>Waiting ({queue.waiting.length})</h2>
                {queue.waiting.length === 0 ? (
                  <p className="muted">The queue is empty.</p>
                ) : (
                  <TokenTable
                    tokens={queue.waiting}
                    column="Expected wait"
                    cell={(t) => waitText(t.estimated_wait_minutes)}
                    actions={(t) => (
                      <ConfirmButton
                        className="btn btn-sm"
                        confirmLabel="Confirm"
                        disabled={busy}
                        aria-label={`Cancel ${t.label}`}
                        onConfirm={() => act(t, "cancel")}
                      >
                        Cancel
                      </ConfirmButton>
                    )}
                  />
                )}
              </section>
              {queue.no_shows.length > 0 && (
                <section className="panel">
                  <h2>No-shows ({queue.no_shows.length})</h2>
                  <TokenTable
                    tokens={queue.no_shows}
                    column="Called"
                    cell={(t) => timeText(t.called_at)}
                    actions={(t) => (
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={busy}
                        onClick={() => act(t, "rejoin")}
                      >
                        Return to queue
                      </button>
                    )}
                  />
                </section>
              )}
            </div>
          </div>
        </>
      )}
    </DataState>
  );
}

function Current({ token, busy, act }) {
  const now = useNow();
  const called = token.status === "called";
  return (
    <>
      <TokenPlate label={token.label} size="xl" tone={called ? "signal" : "plain"} />
      <p>
        <strong>{token.patient_name}</strong>
        <br />
        {token.patient_phone}
      </p>
      <p className="muted">
        {called
          ? `Called ${token.call_count === 1 ? "once" : `${token.call_count} times`}, last ${elapsed(token.called_at, now)} ago`
          : `With you for ${elapsed(token.started_at, now)}`}
      </p>
      {called ? (
        <div className="stack-sm">
          <button type="button" className="btn btn-primary btn-lg" disabled={busy} onClick={() => act(token, "start")}>
            Start visit
          </button>
          <div className="row">
            <button type="button" className="btn" disabled={busy} onClick={() => act(token, "recall")}>
              Call again
            </button>
            <button type="button" className="btn" disabled={busy} onClick={() => act(token, "no-show")}>
              No-show
            </button>
          </div>
        </div>
      ) : (
        <button type="button" className="btn btn-primary btn-lg" disabled={busy} onClick={() => act(token, "complete")}>
          Complete visit
        </button>
      )}
    </>
  );
}

function TokenTable({ tokens, column, cell, actions }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Token</th>
            <th>Patient</th>
            <th>Arrived</th>
            <th>{column}</th>
            <th><span className="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody>
          {tokens.map((t) => (
            <tr key={t.id}>
              <td><strong>{t.label}</strong></td>
              <td>
                {t.patient_name}
                {t.no_show_count > 0 && (
                  <span className="muted small"> (missed {t.no_show_count === 1 ? "a call" : `${t.no_show_count} calls`})</span>
                )}
              </td>
              <td>{timeText(t.created_at)}</td>
              <td>{cell(t)}</td>
              <td className="cell-actions">{actions(t)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
