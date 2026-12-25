"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

interface InstallPromptEvent extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{
    outcome: "accepted" | "dismissed";
    platform: string;
  }>;
}


function subscribeDisplayMode(callback: () => void) {
  const query = window.matchMedia(
    "(display-mode: standalone)"
  );

  query.addEventListener("change", callback);

  return () => {
    query.removeEventListener("change", callback);
  };
}

function getDisplayMode() {
  return window.matchMedia(
    "(display-mode: standalone)"
  ).matches;
}

function getServerDisplayMode() {
  return false;
}

export default function PwaInstall() {
  const [prompt, setPrompt] =
    useState<InstallPromptEvent | null>(null);

  const [installed, setInstalled] = useState(false);

  const standalone = useSyncExternalStore(
    subscribeDisplayMode,
    getDisplayMode,
    getServerDisplayMode
  );

  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const onPrompt = (event: Event) => {
      event.preventDefault();
      setPrompt(event as InstallPromptEvent);
    };

    const onInstalled = () => {
      setInstalled(true);
      setPrompt(null);
    };

    window.addEventListener(
      "beforeinstallprompt", onPrompt
    );

    window.addEventListener(
      "appinstalled", onInstalled
    );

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

    return () => {
      window.removeEventListener(
        "beforeinstallprompt", onPrompt
      );
      window.removeEventListener(
        "appinstalled", onInstalled
      );
    };
  }, []);

  async function install() {
    if (!prompt || busy) return;

    setBusy(true);

    try {
      await prompt.prompt();

      const result = await prompt.userChoice;

      if (result.outcome === "accepted") {
        setInstalled(true);
      }
    } catch (error) {
      console.warn("Installation unavailable", error);
    } finally {
      setPrompt(null);
      setBusy(false);
    }
  }

  if (!prompt || installed || standalone) return null;

  return (
    <button
      type="button"
      onClick={install}
      disabled={busy}
      aria-label="Install AutoStack Library"
      style={{
        position: "fixed",
        right: 16,
        bottom: "calc(80px + env(safe-area-inset-bottom, 0px))",
        zIndex: 1000,
        border: 0,
        borderRadius: 12,
        background: "#783f19",
        color: "#ffffff",
        padding: "12px 18px",
        fontSize: 14,
        fontWeight: 700,
        cursor: busy ? "wait" : "pointer",
        boxShadow: "0 4px 16px rgba(0,0,0,0.18)"
      }}
    >
      {busy ? "Installing..." : "Install App"}
    </button>
  );
}
