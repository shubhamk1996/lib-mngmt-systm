"use client";

import { useCallback, useEffect, useState } from "react";

import { api, DATA_CHANGED_EVENT } from "@/lib/api";
import { errorMessage } from "@/lib/format";

interface State<T> {
  path: string | null;
  data: T | null;
  error: string | null;
}

/** Fetches `path`, and again after any change. Pass null to skip. */
export function useApi<T>(path: string | null, pollMs?: number) {
  const [state, setState] = useState<State<T>>({ path: null, data: null, error: null });
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((value) => value + 1), []);

  useEffect(() => {
    window.addEventListener(DATA_CHANGED_EVENT, reload);
    const timer = pollMs ? window.setInterval(reload, pollMs) : undefined;
    return () => {
      window.removeEventListener(DATA_CHANGED_EVENT, reload);
      window.clearInterval(timer);
    };
  }, [pollMs, reload]);

  useEffect(() => {
    if (!path) return;
    let ignore = false; // drops responses that arrive out of order
    api
      .get<T>(path)
      .then((data) => !ignore && setState({ path, data, error: null }))
      .catch((error: unknown) => {
        if (ignore) return;
        setState((previous) => ({
          path,
          data: previous.path === path ? previous.data : null,
          error: errorMessage(error),
        }));
      });
    return () => {
      ignore = true;
    };
  }, [path, version]);

  const current = state.path === path;
  return {
    data: current ? state.data : null,
    error: current ? state.error : null,
    isLoading: path !== null && !current,
    reload,
  };
}
