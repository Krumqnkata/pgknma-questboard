/*
 * Малки помощници за страниците.
 *
 *   const { data, error, reload } = useData(app("shop/"));
 *   зарежда данните на страницата; reload() ги взима наново след действие.
 *
 *   const { run, busy } = useAction(reload);
 *   run(() => api.post(app("shop/5/buy/")));
 *   прави действие, показва съобщението от сървъра и опреснява страницата и менюто.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { useSession } from "./session";
import { useToast } from "./toast";

export function useData(url) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const latest = useRef(url);

  const load = useCallback(async () => {
    latest.current = url;
    setState((old) => ({ ...old, loading: true }));
    try {
      const data = await api.get(url);
      if (latest.current === url) setState({ data, error: null, loading: false });
      return data;
    } catch (error) {
      if (latest.current === url) setState((old) => ({ ...old, error, loading: false }));
      return null;
    }
  }, [url]);

  useEffect(() => {
    load();
  }, [load]);

  return { ...state, reload: load };
}

export function useAction(reload) {
  const toast = useToast();
  const { refresh } = useSession();
  const [busy, setBusy] = useState(false);

  const run = useCallback(async (action, { quiet = false } = {}) => {
    setBusy(true);
    try {
      const result = await action();
      if (result?.message && !quiet) toast.success(result.message);
      (result?.problems || []).forEach((text) => toast.error(text));
      await Promise.all([reload?.(), refresh()]);
      return result;
    } catch (error) {
      toast.error(error.message);
      return null;
    } finally {
      setBusy(false);
    }
  }, [reload, refresh, toast]);

  return { run, busy };
}

/** Заглавието на раздела в браузъра. */
export function useTitle(title) {
  useEffect(() => {
    document.title = title ? `${title}: Questboard` : "Questboard";
  }, [title]);
}

