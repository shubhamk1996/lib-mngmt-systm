"use client";

import { useState } from "react";

import { errorMessage } from "@/lib/format";

import { Button } from "./Button";
import { Modal } from "./Modal";

interface Props {
  title: string;
  message: string;
  icon: string;
  confirmLabel?: string;
  onConfirm: () => Promise<unknown>;
  onClose: () => void;
}

export function ConfirmModal({ title, message, icon, confirmLabel = "Remove", onConfirm, onClose }: Props) {
  const [error, setError] = useState("");
  const [isBusy, setBusy] = useState(false);

  async function confirm() {
    setBusy(true);
    try {
      await onConfirm();
      onClose();
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  return (
    <Modal title={title} subtitle={message} icon={icon} tone="ember" onClose={onClose}>
      <p className="modal-msg error">{error}</p>
      <div className="modal-actions">
        <Button variant="cancel" onClick={onClose}>
          Cancel
        </Button>
        <Button variant="danger" onClick={confirm} disabled={isBusy}>
          {confirmLabel}
        </Button>
      </div>
    </Modal>
  );
}
