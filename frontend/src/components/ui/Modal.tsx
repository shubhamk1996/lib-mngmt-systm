"use client";

import {
  type ReactNode,
  useLayoutEffect,
  useRef
} from "react";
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

export function Modal({
  title,
  subtitle,
  icon,
  tone = "forest",
  wide,
  onClose,
  children
}: Props) {
  const box = useRef<HTMLDivElement>(null);
  const close = useRef(onClose);

  useLayoutEffect(() => {
    close.current = onClose;
  }, [onClose]);

  useLayoutEffect(() => {
    const dialog = box.current;
    if (!dialog) return;

    const previouslyFocused =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;

    const root = document.documentElement;
    const body = document.body;

    const previousRootOverflow = root.style.overflow;
    const previousBodyOverflow = body.style.overflow;

    const overlay = dialog.parentElement;

    const siblings = Array.from(body.children).filter(
      (element): element is HTMLElement =>
        element instanceof HTMLElement &&
        element !== overlay
    );

    const previousInert = siblings.map(element => ({
      element,
      inert: element.inert
    }));

    root.style.overflow = "hidden";
    body.style.overflow = "hidden";

    for (const element of siblings) {
      element.inert = true;
    }

    function focusable() {
      return Array.from(
        dialog!.querySelectorAll<HTMLElement>(
          'a[href], button, input, select, textarea, [tabindex]'
        )
      ).filter(element =>
        !element.matches(":disabled, [hidden]") &&
        element.tabIndex >= 0 &&
        element.getClientRects().length > 0 &&
        getComputedStyle(element).visibility !== "hidden"
      );
    }

    dialog.focus({ preventScroll: true });

    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        close.current();
        return;
      }

      if (event.key !== "Tab") return;

      const items = focusable();

      if (!items.length) {
        event.preventDefault();
        dialog!.focus();
        return;
      }

      const first = items[0];
      const last = items[items.length - 1];
      const active = document.activeElement;

      if (
        event.shiftKey &&
        (
          active === first ||
          active === dialog ||
          !dialog!.contains(active)
        )
      ) {
        event.preventDefault();
        last.focus();
      } else if (
        !event.shiftKey &&
        (
          active === last ||
          active === dialog ||
          !dialog!.contains(active)
        )
      ) {
        event.preventDefault();
        first.focus();
      }
    }

    function keepFocus(event: FocusEvent) {
      if (
        event.target instanceof Node &&
        !dialog!.contains(event.target)
      ) {
        dialog!.focus({ preventScroll: true });
      }
    }

    document.addEventListener("keydown", onKey, true);
    document.addEventListener("focusin", keepFocus);

    return () => {
      document.removeEventListener("keydown", onKey, true);
      document.removeEventListener("focusin", keepFocus);

      root.style.overflow = previousRootOverflow;
      body.style.overflow = previousBodyOverflow;

      for (const item of previousInert) {
        item.element.inert = item.inert;
      }

      if (previouslyFocused?.isConnected) {
        previouslyFocused.focus({
          preventScroll: true
        });
      }
    };
  }, []);

  return createPortal(
    <div
      className="modal-overlay open"
      onMouseDown={event => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        ref={box}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        tabIndex={-1}
        className={`modal-box ${wide ? "modal-box-wide" : ""}`}
      >
        <header className="modal-header">
          <button
            type="button"
            className="modal-close-control"
            aria-label="Close dialog"
            onClick={onClose}
          >
            ×
          </button>

          <div className={`modal-icon label-plate ${tone}`}>
            {icon}
          </div>

          <h3>{title}</h3>

          {subtitle && (
            <p className="modal-sub">{subtitle}</p>
          )}
        </header>

        <div className="modal-content">
          {children}
        </div>
      </div>
    </div>,
    document.body
  );
}
