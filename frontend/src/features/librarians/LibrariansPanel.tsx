"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { ConfirmModal } from "@/components/ui/ConfirmModal";
import { type Column, DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import type { FieldConfig } from "@/components/ui/FormField";
import { FormModal } from "@/components/ui/FormModal";
import { EmailVerificationHelp } from "@/components/ui/EmailVerificationHelp";
import { SearchInput } from "@/components/ui/SearchInput";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { useSearch } from "@/hooks/useSearch";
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
  { name: "id", label: "Librarian ID", placeholder: "e.g. lib-02" },
  { name: "name", label: "Full Name", placeholder: "e.g. Rajesh Sharma" },
  { name: "email", label: "Email Address", type: "email", placeholder: "e.g. rajesh@gmail.com" },
  { name: "shift", label: "Shift Timing", options: SHIFT_OPTIONS },
  PASSWORD_FIELD,
  PHOTO_FIELD,
];

type Dialog = { type: "add" } | { type: "edit" | "password" | "remove"; librarian: Librarian };

const pathFor = (librarian: Librarian) => `/librarians/${encodeURIComponent(librarian.id)}`;

export function LibrariansPanel() {
  const { data, error, isLoading } = useApi<Librarian[]>("/librarians");
  const { query, setQuery, filtered } = useSearch(data, [
    "id", "name", "email", "shift",
  ]);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [pending, setPending] = useState<{ request_id: string; email: string; photo?: File } | null>(null);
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
        <>
          <SearchInput
            value={query}
            onChange={setQuery}
            placeholder="Search name, ID, email, shift…"
          />
          <Button className="btn-inline" onClick={() => setDialog({ type: "add" })}>
            + Add Librarian
          </Button>
        </>
      }
    >
      <DataTable
        key={query.trim().toLowerCase()}
        columns={columns}
        rows={filtered}
        rowKey={(librarian) => librarian.id}
        emptyText={query.trim() ? "No matching librarians found." : "No librarians yet."}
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
            const ticket = await api.post<{ request_id: string; email: string }>("/registration/start", { kind: "librarian", details: values });
            const photo = form.get("photo");
            setPending({ ...ticket, photo: photo instanceof File && photo.size ? photo : undefined });
            flash("Verification code sent to the librarian email.");
          }}
        />
      )}

      {pending && (
        <FormModal
          title="Verify Librarian Email"
          subtitle={pending.email}
          icon="✉️"
          fields={[{ name: "code", label: "Six-digit email verification code", minLength: 6, maxLength: 6 }]}
          details={<EmailVerificationHelp email={pending.email} onResend={async () => { try { await api.post("/registration/resend", { request_id: pending.request_id }); flash("New code sent."); } catch (error) { flash(errorMessage(error), "error"); } }} />}
          submitLabel="Verify & Register"
          onClose={() => setPending(null)}
          onSubmit={async (values) => {
            const result = await api.post<{ id: string }>("/registration/verify", { request_id: pending.request_id, code: values.code });
            if (pending.photo) {
              const photo = new FormData();
              photo.set("photo", pending.photo);
              await api.put(`/librarians/${encodeURIComponent(result.id)}/photo`, photo).catch((error: unknown) => flash(`Account verified; photo upload failed: ${errorMessage(error)}`, "error"));
            }
            flash("Librarian email verified and account registered.");
            setPending(null);
          }}
        />
      )}

      {dialog?.type === "edit" && (
        <FormModal
          title="Edit Librarian"
          subtitle={dialog.librarian.id}
          icon="✏️"
          fields={[
            { name: "name", label: "Full Name", defaultValue: dialog.librarian.name ?? "" },
            {
              name: "email",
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
