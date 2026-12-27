// Where the server is. Empty when it shares the site's address, as in local development.
export const SERVER_URL = (import.meta.env.VITE_API_URL ?? "").trim().replace(/\/+$/, "");

const TOKEN_KEY = "opd.session";

let onSessionEnded = () => {};

export const session = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (token) => sessionStorage.setItem(TOKEN_KEY, token),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
  onEnded: (handler) => {
    onSessionEnded = handler;
  },
};

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function send(method, path, body) {
  const token = session.get();
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`${SERVER_URL}/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "offline", "Cannot reach the server. Check the connection and try again.");
  }
  if (response.ok) return response;

  const { error } = await response.json().catch(() => ({}));
  if (response.status === 401 && token) {
    session.clear();
    onSessionEnded();
  }
  throw new ApiError(
    response.status,
    error?.code ?? "server_error",
    error?.message ?? "The server had a problem. Try again in a moment.",
  );
}

const json = async (...args) => {
  const response = await send(...args);
  return response.status === 204 ? null : response.json();
};

const day = (date) => (date ? `?date=${date}` : "");

export const api = {
  login: (username, password) => json("POST", "/auth/login", { username, password }),
  logout: () => json("POST", "/auth/logout"),
  me: () => json("GET", "/auth/me"),

  register: (details) => json("POST", "/tokens", details),
  token: (code) => json("GET", `/tokens/${encodeURIComponent(code)}`),
  tokenAction: (code, action) => json("POST", `/tokens/${encodeURIComponent(code)}/${action}`),

  queues: () => json("GET", "/queues"),
  staffQueue: (departmentId) => json("GET", `/queues/${departmentId}/staff`),
  callNext: (departmentId, counter) =>
    json("POST", `/queues/${departmentId}/call-next`, { counter }),
  staffAction: (departmentId, tokenId, action) =>
    json("POST", `/queues/${departmentId}/tokens/${tokenId}/${action}`),

  departments: () => json("GET", "/departments"),
  allDepartments: () => json("GET", "/departments/all"),
  createDepartment: (data) => json("POST", "/departments", data),
  updateDepartment: (id, data) => json("PATCH", `/departments/${id}`, data),

  users: () => json("GET", "/users"),
  createUser: (data) => json("POST", "/users", data),
  updateUser: (id, data) => json("PATCH", `/users/${id}`, data),

  dailyReport: (date) => json("GET", `/reports/daily${day(date)}`),
  dailyReportCsv: async (date) => (await send("GET", `/reports/daily.csv${day(date)}`)).blob(),
};
