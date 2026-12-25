"use client";

import { createContext, type ReactNode, useCallback, useContext, useEffect, useState } from "react";

interface Flash {
  text: string;
  tone: "success" | "error";
}

const FlashContext = createContext<(text: string, tone?: Flash["tone"]) => void>(() => {});

export const useFlash = () => useContext(FlashContext);

export function FlashProvider({ children }: { children: ReactNode }) {
  const [flash, setFlash] = useState<Flash | null>(null);
  const show = useCallback(
    (text: string, tone: Flash["tone"] = "success") => setFlash({ text, tone }),
    [],
  );

  useEffect(() => {
    if (!flash) return;
    const timer = window.setTimeout(() => setFlash(null), 6000);
    return () => window.clearTimeout(timer);
  }, [flash]);

  return (
    <FlashContext.Provider value={show}>
      {flash && (
        <div className="flash-stack" role="status">
          <div className={`flash-banner ${flash.tone}`}>{flash.text}</div>
        </div>
      )}
      {children}
    </FlashContext.Provider>
  );
}
