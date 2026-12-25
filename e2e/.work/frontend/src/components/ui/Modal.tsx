"use client";

import { type ReactNode, useEffect } from "react";
import { createPortal } from "react-dom";

interface Props {
  title: string;
  subtitle?: string;
  icon: string;
  tone?: "forest" | "ember" | "info";
  wide?: boolean;
  onClose: () => void;
  children: ReactNode;
}

/** Mount it to open it; unmounting closes it and clears its state. */
export function Modal({ title, subtitle, icon, tone = "forest", wide, onClose, children }: Props) {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  // Rendered on <body> so card and table styles don't leak into the dialog.
  return createPortal(
    <div
      className="modal-overlay open"
      onMouseDown={(event) => event.target === event.currentTarget && onClose()}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`modal-box ${wide ? "modal-box-wide" : ""}`}
      >
        <div className={`modal-icon label-plate ${tone}`}>{icon}</div>
        <h3>{title}</h3>
        {subtitle && <p className="modal-sub">{subtitle}</p>}
        {children}
      </div>
    </div>,
    document.body,
  );
}
