import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api, session } from "../services/api.js";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(() => !session.get());

  useEffect(() => {
    session.onEnded(() => setUser(null));
    if (!session.get()) return;
    api
      .me()
      .then(setUser)
      .catch(() => {})
      .finally(() => setReady(true));
  }, []);

  const value = useMemo(
    () => ({
      user,
      ready,
      async login(username, password) {
        const result = await api.login(username, password);
        session.set(result.access_token);
        setUser(result.user);
      },
      async logout() {
        await api.logout().catch(() => {});
        session.clear();
        setUser(null);
      },
    }),
    [user, ready],
  );
  return <AuthContext value={value}>{children}</AuthContext>;
}
