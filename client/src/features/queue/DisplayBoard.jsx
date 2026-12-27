import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { DataState, TokenPlate } from "../../components/ui.jsx";
import { useLiveData } from "../../hooks/useLiveData.js";
import { useNow } from "../../hooks/useNow.js";
import { api } from "../../services/api.js";
import { waitText } from "../../utils/format.js";

const FLASH_MS = 15000;
const COUNTERS_SHOWN = 3;

/** Waiting-room screen. /display?dept=CAR,ENT limits it to those departments. */
export default function DisplayBoard() {
  const [params] = useSearchParams();
  const live = useLiveData(api.queues, "queues");
  const [sound, setSound] = useState(false);
  const now = useNow(1000);

  const wanted = params.get("dept")?.toUpperCase().split(",");
  const queues = live.data?.filter((q) => !wanted || wanted.includes(q.department.code)) ?? null;
  const flashing = useNewCalls(queues, sound);

  function toggleSound() {
    if (!sound) speak("Announcements on"); // browsers allow speech only after a click
    else window.speechSynthesis?.cancel();
    setSound(!sound);
  }

  return (
    <main className="board">
      <header className="board-header">
        <h1>Now serving</h1>
        {"speechSynthesis" in window && (
          <button type="button" className="btn btn-on-dark" onClick={toggleSound}>
            {sound ? "Turn announcements off" : "Turn announcements on"}
          </button>
        )}
        <time>{new Date(now).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</time>
      </header>
      <DataState data={queues} error={live.error}>
        {queues?.length === 0 && <p>No departments are open.</p>}
        <div className="board-grid">
          {queues?.map((queue) => (
            <BoardPanel key={queue.department.id} queue={queue} flashing={flashing} now={now} />
          ))}
        </div>
      </DataState>
    </main>
  );
}

function BoardPanel({ queue, flashing, now }) {
  const shown = queue.now_serving.slice(0, COUNTERS_SHOWN);
  return (
    <section className="board-panel">
      <h2>{queue.department.name}</h2>
      {shown.length === 0 && <p className="board-idle">No one at the counter</p>}
      <ul className="board-calls">
        {shown.map((call) => (
          <li key={call.label} className={flashing[call.label] > now ? "is-new" : undefined}>
            <TokenPlate
              label={call.label}
              size="lg"
              tone={call.status === "called" ? "signal" : "plain"}
            />
            <span className="board-counter">
              <small>Counter</small> {call.counter}
            </span>
          </li>
        ))}
      </ul>
      <dl className="board-next">
        {queue.next_labels.length > 0 && (
          <div>
            <dt>Next</dt>
            <dd>{labelList(queue.next_labels)}</dd>
          </div>
        )}
        {queue.missed_labels.length > 0 && (
          <div>
            <dt>Missed call</dt>
            <dd>{labelList(queue.missed_labels.slice(-6))}</dd>
          </div>
        )}
        <div>
          <dt>Waiting</dt>
          <dd>
            {queue.waiting_count}
            {queue.waiting_count > 0 && ` (${waitText(queue.estimated_wait_minutes).toLowerCase()} if you join now)`}
          </dd>
        </div>
      </dl>
    </section>
  );
}

/** Non-breaking hyphens keep each token number on one line. */
function labelList(labels) {
  return labels.join("  ").replaceAll("-", "\u2011");
}

function speak(text) {
  window.speechSynthesis?.speak(new SpeechSynthesisUtterance(text));
}

/** Labels called since the last update, mapped to when they stop flashing. */
function useNewCalls(queues, sound) {
  const seen = useRef(null);
  const [flashing, setFlashing] = useState({});

  useEffect(() => {
    if (!queues) return;
    const calls = queues.flatMap((q) => q.now_serving).filter((c) => c.status === "called");
    const keyOf = (call) => `${call.label}/${call.called_at}`;
    const fresh = seen.current ? calls.filter((c) => !seen.current.has(keyOf(c))) : [];
    seen.current = new Set(calls.map(keyOf));
    if (fresh.length === 0) return;

    const until = Date.now() + FLASH_MS;
    setFlashing((old) => ({ ...old, ...Object.fromEntries(fresh.map((c) => [c.label, until])) }));
    if (sound)
      fresh.forEach((c) => {
        const [code, number] = c.label.split("-");
        speak(`Token ${code.split("").join(" ")}, ${Number(number)}, please go to counter ${c.counter}`);
      });
  }, [queues, sound]);

  return flashing;
}
