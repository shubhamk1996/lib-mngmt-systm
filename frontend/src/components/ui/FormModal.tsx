"use client";

import { type ComponentProps, type FormEvent, type ReactNode, useState } from "react";

import { errorMessage } from "@/lib/format";

import { Button } from "./Button";
import { type FieldConfig, FormField } from "./FormField";
import { Modal } from "./Modal";

type Props = Omit<ComponentProps<typeof Modal>, "children"> & {
  fields: FieldConfig[];
  submitLabel: string;
  /** Shown above the fields. */
  details?: ReactNode;
  canSubmit?: boolean;
  onSubmit: (values: Record<string, string>, form: FormData) => Promise<unknown>;
};

/** A modal form built from a field list. It stays open if saving fails. */
export function FormModal({ fields, submitLabel, onSubmit, details, canSubmit = true, ...modal }: Props) {
  const [error, setError] = useState("");
  const [isSaving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isSaving || !canSubmit) return;
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(form) as Record<string, string>;
    setSaving(true);
    setError("");
    try {
      await onSubmit(values, form);
      modal.onClose();
    } catch (failure) {
      setError(errorMessage(failure));
      setSaving(false);
    }
  }

  return (
    <Modal {...modal}>
      <form onSubmit={handleSubmit}>
        <div className="modal-scroll">
        {details}
        {fields.map((field) => (
          <FormField key={field.name} {...field} />
        ))}
        <p className="modal-msg error">{error}</p>
        </div>
        <div className="modal-actions">
          <Button variant="cancel" onClick={modal.onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isSaving || !canSubmit}>
            {submitLabel}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
