import { useEffect } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ConfirmButton, DataState, Notice, TokenPlate } from "../../components/ui.jsx";
import { useAction } from "../../hooks/useAction.js";
import { useLiveData } from "../../hooks/useLiveData.js";
import { api } from "../../services/api.js";
import { waitText } from "../../utils/format.js";

const OUTCOMES = {
  existing: "You already had a token for this department today. Here it is.",
  rejoined: "You missed your call earlier, so you are back at the end of the queue.",
};

export default function TokenStatus() {
  const { code } = useParams();
  const { state } = useLocation();
  const live = useLiveData(() => api.token(code), code);
  const token = live.data;

  // Buzz and change the tab title on every call, including repeats.
  const call = token?.status === "called" ? token.call_count : 0;
  useEffect(() => {
    if (!call) return;
    navigator.vibrate?.([300, 150, 300]);
    const title = document.title;
    document.title = "Your turn now";
    return () => {
      document.title = title;
    };
  }, [call]);

  return (
    <div className="page">
      <DataState {...live}>
        {token && <Status token={token} outcome={state?.outcome} refresh={live.refresh} />}
      </DataState>
    </div>
  );
}

function Status({ token, outcome, refresh }) {
  const { run, busy, error } = useAction();
  const act = (action) =>
    run(async () => {
      try {
        await api.tokenAction(token.access_code, action);
      } finally {
        await refresh();
      }
    });
  const status = token.expired ? "expired" : token.status;

  return (
    <div className="stack">
      {status === "waiting" && <Notice>{OUTCOMES[outcome]}</Notice>}
      <section className={`status status-${status}`} aria-live="polite">
        <p className="status-department">{token.department_name}</p>
        <TokenPlate label={token.label} size="xl" tone="plain" />
        <Headline status={status} token={token} />
      </section>
      <Notice tone="error">{error}</Notice>

      {status === "waiting" && (
        <>
          <p className="muted">
            The wait is an estimate and changes as visits run longer or shorter. Keep this page
            open and stay close to the waiting area.
          </p>
          <ConfirmButton
            className="btn btn-lg btn-danger"
            confirmLabel="Press again to give up your place"
            onConfirm={() => act("cancel")}
            disabled={busy}
          >
            Leave the queue
          </ConfirmButton>
        </>
      )}
      {status === "no_show" && (
        <button type="button" className="btn btn-primary btn-lg" disabled={busy} onClick={() => act("rejoin")}>
          I’m here, put me back in the queue
        </button>
      )}
      {["completed", "cancelled", "expired"].includes(status) && (
        <Link className="btn btn-primary btn-lg" to="/">Get a new token</Link>
      )}
    </div>
  );
}

function Headline({ status, token }) {
  switch (status) {
    case "waiting":
      return (
        <dl className="status-figures">
          <div>
            <dt>Ahead of you</dt>
            <dd>{token.people_ahead === 0 ? "You’re next" : token.people_ahead}</dd>
          </div>
          <div>
            <dt>Expected wait</dt>
            <dd>{waitText(token.estimated_wait_minutes)}</dd>
          </div>
        </dl>
      );
    case "called":
      return <h1>Go to counter {token.counter} now</h1>;
    case "serving":
      return <h1>You’re being seen at counter {token.counter}</h1>;
    case "no_show":
      return (
        <>
          <h1>You missed your call</h1>
          <p>You can rejoin with the same token, at the end of the queue.</p>
        </>
      );
    case "completed":
      return <h1>Your visit is complete</h1>;
    case "cancelled":
      return <h1>You left the queue</h1>;
    default:
      return <h1>This token was for another day</h1>;
  }
}
