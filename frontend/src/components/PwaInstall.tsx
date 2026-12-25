"use client";

import { useEffect } from "react";

export default function PwaInstall() {
  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js", {
          scope: "/",
          updateViaCache: "none"
        })
        .then(registration => registration.update())
        .catch(error => {
          console.warn("PWA registration failed", error);
        });
    }
  }, []);

  return null;
}
