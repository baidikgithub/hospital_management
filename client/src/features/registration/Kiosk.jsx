import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";
import { TokenPlate } from "../../components/ui.jsx";
import { useNow } from "../../hooks/useNow.js";
import { peopleText, timeText, waitText } from "../../utils/format.js";
import RegistrationForm from "./RegistrationForm.jsx";

const TICKET_SECONDS = 30;
const IDLE_SECONDS = 90;

/** Shared touch screen: never leaves one patient's details for the next. */
export default function Kiosk() {
  const [ticket, setTicket] = useState(null);
  const [visit, setVisit] = useState(0);

  function reset() {
    setTicket(null);
    setVisit((n) => n + 1); // remounts the form, clearing what was typed
  }

  useEffect(() => {
    if (ticket) return;
    let timer;
    const restart = () => {
      clearTimeout(timer);
      timer = setTimeout(reset, IDLE_SECONDS * 1000);
    };
    restart();
    window.addEventListener("pointerdown", restart);
    window.addEventListener("keydown", restart);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("pointerdown", restart);
      window.removeEventListener("keydown", restart);
    };
  }, [ticket, visit]);

  return (
    <main className="kiosk">
      {ticket ? (
        <Ticket {...ticket} onDone={reset} />
      ) : (
        <>
          <h1>Get a token</h1>
          <RegistrationForm key={visit} source="kiosk" onRegistered={setTicket} />
        </>
      )}
    </main>
  );
}

const HEADINGS = {
  created: "Your token",
  existing: "You already have a token",
  rejoined: "You are back in the queue",
};

function Ticket({ outcome, token, onDone }) {
  const [shownAt] = useState(() => Date.now());
  const left = TICKET_SECONDS - Math.floor((useNow() - shownAt) / 1000);
  useEffect(() => {
    if (left <= 0) onDone();
  }, [left, onDone]);

  return (
    <>
      <section className="ticket">
        <h1>{HEADINGS[outcome]}</h1>
        <TokenPlate label={token.label} size="xl" />
        <p className="ticket-department">{token.department_name}</p>
        {token.status === "waiting" ? (
          <p>
            {token.people_ahead === 0 ? "You are next." : `${peopleText(token.people_ahead)} ahead of you.`}{" "}
            {token.estimated_wait_minutes > 0 && waitText(token.estimated_wait_minutes)}
          </p>
        ) : (
          <p><strong>Please go to counter {token.counter} now.</strong></p>
        )}
        <div className="ticket-qr">
          <QRCodeSVG value={`${window.location.origin}/t/${token.access_code}`} size={168} marginSize={2} />
          <p>Scan to follow the queue on your phone</p>
        </div>
        <p className="muted">Issued {timeText(token.created_at)}</p>
      </section>
      <div className="row no-print">
        <button type="button" className="btn btn-lg" onClick={() => window.print()}>Print token</button>
        <button type="button" className="btn btn-primary btn-lg" onClick={onDone}>
          Done ({Math.max(left, 0)})
        </button>
      </div>
    </>
  );
}
