import { useCallback, useEffect, useRef, useState } from "react";
import { subscribe } from "../services/live.js";

const REFRESH_MS = 15000; // keeps waits moving, and covers a dropped socket

/**
 * Loads data and keeps it current: on every queue change, and every 15 seconds.
 * `key` identifies what is loaded; changing it starts over. `departmentId`
 * skips changes in other departments.
 */
export function useLiveData(load, key, departmentId) {
  const [state, setState] = useState({ key, data: null, error: null });
  const loadRef = useRef(load);
  loadRef.current = load;
  const latest = useRef(0);

  const refresh = useCallback(async () => {
    const request = ++latest.current;
    try {
      const data = await loadRef.current();
      if (request === latest.current) setState({ key, data, error: null });
    } catch (error) {
      // Keep showing the last known data; `error` lets the screen say it is stale.
      if (request === latest.current)
        setState((old) => ({ key, data: old.key === key ? old.data : null, error }));
    }
  }, [key]);

  useEffect(() => {
    let debounce;
    refresh();
    const timer = setInterval(refresh, REFRESH_MS);
    const unsubscribe = subscribe((message) => {
      if (message.type === "queue_changed" && departmentId && message.department_id !== departmentId)
        return;
      clearTimeout(debounce);
      debounce = setTimeout(refresh, 100);
    });
    return () => {
      latest.current++;
      clearInterval(timer);
      clearTimeout(debounce);
      unsubscribe();
    };
  }, [refresh, departmentId]);

  const current = state.key === key ? state : { data: null, error: null };
  return { data: current.data, error: current.error, refresh };
}
