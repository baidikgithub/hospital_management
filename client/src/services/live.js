// One WebSocket shared by the whole page. It only says "something changed";
// screens refetch what they need. It reconnects by itself.

import { SERVER_URL } from "./api.js";

const listeners = new Set();
let socket = null;
let retryTimer = null;
let retryDelay = 1000;

function connect() {
  const base = (SERVER_URL || window.location.origin).replace(/^http/, "ws");
  const current = new WebSocket(`${base}/ws/queues`);
  socket = current;
  current.onmessage = (event) => {
    retryDelay = 1000;
    const message = JSON.parse(event.data);
    listeners.forEach((listener) => listener(message));
  };
  current.onclose = () => {
    if (socket !== current) return;
    socket = null;
    if (listeners.size === 0) return; // the next subscriber reconnects
    retryTimer = setTimeout(connect, retryDelay);
    retryDelay = Math.min(retryDelay * 2, 30000);
  };
}

export function subscribe(listener) {
  listeners.add(listener);
  if (!socket) {
    clearTimeout(retryTimer);
    connect();
  }
  return () => listeners.delete(listener);
}
