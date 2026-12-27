import { useEffect, useState } from "react";

/** A token number, drawn like the sign it is announced on. */
export function TokenPlate({ label, size = "md", tone = "signal" }) {
  const [code, number] = label.split("-");
  return (
    <span className={`plate plate-${size} plate-${tone}`}>
      <span className="plate-code">{code}</span>
      <span className="plate-number">{number}</span>
    </span>
  );
}

export function Notice({ tone = "info", children }) {
  if (!children) return null;
  return (
    <p className={`notice notice-${tone}`} role={tone === "error" ? "alert" : "status"}>
      {children}
    </p>
  );
}

export function Field({ label, hint, children }) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  );
}

/** Loading and failure states for a useLiveData result. */
export function DataState({ data, error, children }) {
  if (data === null)
    return error ? <Notice tone="error">{error.message}</Notice> : <p className="muted">Loading…</p>;
  return (
    <>
      {error && <Notice tone="error">Not up to date. {error.message}</Notice>}
      {children}
    </>
  );
}

/** Needs a second press within four seconds, for actions that cannot be undone. */
export function ConfirmButton({ confirmLabel, onConfirm, children, ...props }) {
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (!armed) return;
    const timer = setTimeout(() => setArmed(false), 4000);
    return () => clearTimeout(timer);
  }, [armed]);
  return (
    <button
      type="button"
      {...props}
      onClick={() => {
        if (armed) onConfirm();
        setArmed(!armed);
      }}
    >
      {armed ? confirmLabel : children}
    </button>
  );
}
