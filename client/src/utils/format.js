export function waitText(minutes) {
  if (minutes === 0) return "No wait";
  if (minutes < 60) return `About ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `About ${hours} h ${rest} min` : `About ${hours} h`;
}

export function peopleText(count) {
  return count === 1 ? "1 person" : `${count} people`;
}

/** "4:07" since an ISO timestamp. */
export function elapsed(since, now) {
  const seconds = Math.max(0, Math.floor((now - new Date(since)) / 1000));
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

export function timeText(iso) {
  return new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

/** Formats "2026-03-10" without shifting it across timezones. */
export function dayText(date, options = { weekday: "short", day: "numeric", month: "short" }) {
  return new Date(`${date}T12:00:00`).toLocaleDateString([], options);
}

export function hourText(hour) {
  return `${hour % 12 || 12} ${hour < 12 ? "am" : "pm"}`;
}

export function minutesText(value) {
  return value === null ? "–" : `${value} min`;
}
