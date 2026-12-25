"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { ConfirmModal } from "@/components/ui/ConfirmModal";
import { type Column, DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import type { FieldConfig } from "@/components/ui/FormField";
import { FormModal } from "@/components/ui/FormModal";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/format";
import { SHIFT_OPTIONS } from "@/lib/options";
import type { Librarian, Message } from "@/types/library";

const PASSWORD_FIELD: FieldConfig = {
  name: "password",
  label: "Password (min 6 characters)",
  type: "password",
  minLength: 6,
};

const PHOTO_FIELD: FieldConfig = {
  name: "photo",
  label: "Photo (JPG or PNG, max 5 MB)",
  type: "file",
  accept: "image/png,image/jpeg",
  optional: true,
};

const ADD_FIELDS: FieldConfig[] = [
  { name: "id", maxLength: 50, label: "Librarian ID", placeholder: "e.g. lib-02" },
  { name: "name", maxLength: 150, label: "Full Name", placeholder: "e.g. Rajesh Sharma" },
  {
    name: "email",
    maxLength: 150,
    label: "Email Address",
    type: "email",
    placeholder: "e.g. rajesh@gmail.com",
  },
  { name: "shift", label: "Shift Timing", options: SHIFT_OPTIONS },
  PASSWORD_FIELD,
  PHOTO_FIELD,
];

type Dialog = { type: "add" } | { type: "edit" | "password" | "remove"; librarian: Librarian };

const pathFor = (librarian: Librarian) => `/librarians/${encodeURIComponent(librarian.id)}`;

export function LibrariansPanel() {
  const { data, error, isLoading } = useApi<Librarian[]>("/librarians");
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const flash = useFlash();
  const close = () => setDialog(null);

  async function savePhoto(id: string, form: FormData) {
    const photo = form.get("photo");
    if (!(photo instanceof File) || !photo.size) return;
    const body = new FormData();
    body.set("photo", photo);
    await api.put(`/librarians/${encodeURIComponent(id)}/photo`, body);
  }

  const columns: Column<Librarian>[] = [
    {
      header: "Photo",
      cell: (l) =>
        l.photo ? (
          // Private file behind the session cookie, so next/image cannot fetch it.
          // eslint-disable-next-line @next/next/no-img-element
          <img className="avatar-img" src={`/api/files/${l.photo}`} alt={l.name ?? ""} />
        ) : (
          "—"
        ),
    },
    { header: "ID", cell: (l) => l.id, className: "mono" },
    { header: "Name", cell: (l) => l.name },
    { header: "Email", cell: (l) => l.email },
    { header: "Shift", cell: (l) => l.shift },
    { header: "Status", cell: (l) => <Badge tone="active">{l.status ?? "Active"}</Badge> },
    {
      header: "Action",
      cell: (librarian) => (
        <div className="row-actions">
          <Button variant="remove" onClick={() => setDialog({ type: "remove", librarian })}>
            Remove
          </Button>
          <Button variant="edit" onClick={() => setDialog({ type: "edit", librarian })}>
            Edit
          </Button>
          <Button variant="edit" onClick={() => setDialog({ type: "password", librarian })}>
            Change Password
          </Button>
        </div>
      ),
    },
  ];

  return (
    <TableCard
      title="Librarians Directory"
      actions={
        <Button className="btn-inline" onClick={() => setDialog({ type: "add" })}>
          + Add Librarian
        </Button>
      }
    >
      <DataTable
        columns={columns}
        rows={data ?? []}
        rowKey={(librarian) => librarian.id}
        emptyText="No librarians yet."
        isLoading={isLoading}
        error={error}
      />

      {dialog?.type === "add" && (
        <FormModal
          title="Add New Librarian"
          subtitle="Register a librarian and give them portal access."
          icon="👤"
          fields={ADD_FIELDS}
          submitLabel="+ Register Librarian"
          onClose={close}
          onSubmit={async (values, form) => {
            await api.post("/librarians", values);
            flash("Librarian registered.");
            // The account exists now, so a bad photo must not keep the form open.
            await savePhoto(values.id.trim(), form).catch((failure: unknown) =>
              flash(`Registered, but the photo failed: ${errorMessage(failure)}`, "error"),
            );
          }}
        />
      )}

      {dialog?.type === "edit" && (
        <FormModal
          title="Edit Librarian"
          subtitle={dialog.librarian.id}
          icon="✏️"
          fields={[
            {
              name: "name",
              maxLength: 150,
              label: "Full Name",
              defaultValue: dialog.librarian.name ?? "",
            },
            {
              name: "email",
              maxLength: 150,
              label: "Email Address",
              type: "email",
              defaultValue: dialog.librarian.email ?? "",
            },
            {
              name: "shift",
              label: "Shift Timing",
              options: SHIFT_OPTIONS,
              defaultValue: dialog.librarian.shift ?? "Morning",
            },
            PHOTO_FIELD,
          ]}
          submitLabel="Save"
          onClose={close}
          onSubmit={async (values, form) => {
            await api.put(pathFor(dialog.librarian), values);
            await savePhoto(dialog.librarian.id, form);
            flash("Librarian updated.");
          }}
        />
      )}

      {dialog?.type === "password" && (
        <FormModal
          title="Change Password"
          subtitle={`Librarian ID: ${dialog.librarian.id}`}
          icon="🔒"
          tone="ember"
          fields={[PASSWORD_FIELD]}
          submitLabel="Save"
          onClose={close}
          onSubmit={async (values) => {
            const path = `${pathFor(dialog.librarian)}/password`;
            flash((await api.put<Message>(path, values)).message);
          }}
        />
      )}

      {dialog?.type === "remove" && (
        <ConfirmModal
          title="Remove Librarian"
          message={`Remove ${dialog.librarian.name} (${dialog.librarian.id})? This cannot be undone.`}
          icon="👤"
          onClose={close}
          onConfirm={async () => {
            flash((await api.delete<Message>(pathFor(dialog.librarian))).message);
          }}
        />
      )}
    </TableCard>
  );
}
