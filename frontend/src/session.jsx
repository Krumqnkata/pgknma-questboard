/*
 * Сесията: кой е влязъл, името и логото на училището и броячите в менюто.
 * Зарежда се веднъж при отваряне на сайта и отново след всяко действие (refresh),
 * за да са верни броячите („3 заявки чакат“, „2 нови известия“).
 */
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, app } from "./api";
import { paintGuildColors } from "./guildColors";

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
  const [session, setSession] = useState(null);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const data = await api.get(app("session/"));
      setSession(data);
      setError(null);
      return data;
    } catch (problem) {
      setError(problem);
      return null;
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Цветът на сайта е на основната гилдия на ученика, на учителите или на администратора.
  const theme = session?.user?.theme || "";
  useEffect(() => {
    if (theme) document.documentElement.dataset.accent = theme;
    else delete document.documentElement.dataset.accent;
  }, [theme]);

  // Цветовете на гилдиите, сменени от администратора. Текстът е ключ, за да се
  // пребоядисва само когато цветовете наистина са други.
  const guildColors = JSON.stringify(session?.guild_colors || {});
  useEffect(() => {
    paintGuildColors(JSON.parse(guildColors));
  }, [guildColors]);

  const login = useCallback(async (email, password) => {
    const data = await api.post(app("login/"), { email, password });
    setSession(data);
    return data;
  }, []);

  const logout = useCallback(async () => {
    const data = await api.post(app("logout/"));
    // След изход разговорът с асистента се изчиства: на общ компютър следващият не го вижда.
    try { sessionStorage.removeItem("qb-chat"); } catch { /* няма какво да се чисти */ }
    setSession(data);
  }, []);

  const value = { ...(session || {}), ready: session !== null, error, refresh, login, logout, setSession };
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  return useContext(SessionContext);
}
