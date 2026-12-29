"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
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
import { orDash, errorMessage } from "@/lib/format";
import { USER_TYPE_OPTIONS, YEAR_OPTIONS } from "@/lib/options";
import type { Message, User } from "@/types/library";

import { UserLink } from "./UserLink";

const PASSWORD: FieldConfig = {
  name: "password",
  label: "Password (min 6 characters)",
  type: "password",
  minLength: 6,
};

const fields = (user?: User): FieldConfig[] => [
  {
    name: "user_type",
    label: "User Type",
    options: USER_TYPE_OPTIONS,
    defaultValue: user?.user_type,
  },
  { name: "prn", label: "PRN / Employee ID", defaultValue: user?.prn ?? "" },
  { name: "name", label: "Full Name", defaultValue: user?.name ?? "" },
  { name: "email", label: "Email", type: "email", defaultValue: user?.email ?? "" },
  {
    name: "course",
    label: "Course",
    placeholder: "e.g. Diploma, B.Tech",
    defaultValue: user?.course ?? "",
  },
  {
    name: "subcourse",
    label: "Sub-course / Branch",
    placeholder: "e.g. Mechanical Engineering",
    defaultValue: user?.subcourse ?? "",
  },
  {
    name: "year",
    label: "Year (ignored for staff)",
    options: [{ value: "", label: "Not applicable" }, ...YEAR_OPTIONS],
    defaultValue: user?.year ?? "",
  },
  { name: "contact", label: "Contact No.", optional: true, defaultValue: user?.contact ?? "" },
];

type VerificationState = {
  pending: { request_id: string; id: string; email: string; name: string; mode: "register" | "email" }[];
  verified: Record<string, string>;
};
type PendingTicket = { request_id: string; email: string; mode: "register" | "email" };

type Dialog = { type: "add" } | { type: "edit" | "password" | "remove"; user: User };

const pathFor = (user: User) => `/users/${encodeURIComponent(user.id)}`;

export function UsersPanel() {
  const { data, error, isLoading } = useApi<User[]>("/users");
  const { data: verification } = useApi<VerificationState>("/registration/state");
  const { query, setQuery, filtered } = useSearch(data, ["id", "name", "prn", "user_type"]);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [pending, setPending] = useState<PendingTicket | null>(null);
  const flash = useFlash();
  const close = () => setDialog(null);
  const isVerified = (u: User) =>
    !!u.email && verification?.verified[u.id]?.toLowerCase() === u.email.toLowerCase();

  async function startEmailVerification(user: User, email: string) {
    const ticket = await api.post<{ request_id: string; email: string }>("/registration/email/start", {
      kind: "user", account_id: user.id, email,
    });
    setPending({ ...ticket, mode: "email" });
    flash("Verification code sent. The existing email stays unchanged until verified.");
  }

  const columns: Column<User>[] = [
    { header: "User ID", cell: (u) => u.id, className: "mono" },
    { header: "User Type", cell: (u) => u.user_type },
    { header: "PRN / Emp ID", cell: (u) => u.prn, className: "mono" },
    { header: "Name", cell: (u) => <UserLink id={u.id} name={u.name} /> },
    { header: "Email", cell: (u) => (
      <div className="verification-badges">
        <span>{u.email ?? "—"}</span>
        <Badge tone={isVerified(u) ? "active" : "issued"}>
          {isVerified(u) ? "Verified" : "Not verified"}
        </Badge>
      </div>
    ) },
    { header: "Course", cell: (u) => orDash(u.course) },
    { header: "Sub-course", cell: (u) => orDash(u.subcourse) },
    { header: "Year", cell: (u) => orDash(u.year) },
    {
      header: "Action",
      cell: (user) => (
        <div className="row-actions">
          <Button variant="edit" onClick={() => {
            void startEmailVerification(user, user.email ?? "").catch((err: unknown) => flash(errorMessage(err), "error"));
          }}>
            {isVerified(user) ? "Reverify Email" : "Verify Email"}
          </Button>
          <Button variant="edit" onClick={() => setDialog({ type: "edit", user })}>
            Edit
          </Button>
          <Button variant="edit" onClick={() => setDialog({ type: "password", user })}>
            Set Password
          </Button>
          <Button variant="remove" onClick={() => setDialog({ type: "remove", user })}>
            Remove
          </Button>
        </div>
      ),
    },
  ];

  return (
    <TableCard
      title="User Directory"
      actions={
        <>
          <SearchInput value={query} onChange={setQuery} placeholder="Search name, ID, type…" />
          <Button className="btn-inline" onClick={() => setDialog({ type: "add" })}>
            + Add User
          </Button>
        </>
      }
    >
      <DataTable
        columns={columns}
        rows={filtered}
        rowKey={(user) => user.id}
        emptyText="No users found."
        isLoading={isLoading}
        error={error}
      />
      {!!verification?.pending.length && (
        <section className="pending-verification-list" aria-label="Pending user registrations">
          <strong>Pending email verification</strong>
          {verification.pending.map((item) => (
            <div key={item.request_id} className="pending-verification-item">
              <span>{item.name || item.id} · {item.email} <Badge tone="issued">{item.mode === "email" ? "Email change pending" : "Registration pending"}</Badge></span>
              <Button variant="edit" onClick={() => setPending({ request_id: item.request_id, email: item.email, mode: item.mode })}>
                Enter verification code
              </Button>
            </div>
          ))}
          <p className="field-hint">An unverified registration is not an active account. Expired codes require registration again.</p>
        </section>
      )}
      {dialog?.type === "add" && (
        <FormModal
          title="User Registration"
          subtitle="Register a student or staff member."
          icon="🎓"
          wide
          fields={[{ name: "id", label: "User ID" }, ...fields(), PASSWORD]}
          submitLabel="+ Register User"
          onClose={close}
          onSubmit={async (values) => {
            const ticket = await api.post<{ request_id: string; email: string }>("/registration/start", { kind: "user", details: values });
            setPending({ ...ticket, mode: "register" });
            flash("Verification code sent to user email.");
          }}
        />
      )}
      {pending && (
        <FormModal
          title={pending.mode === "email" ? "Verify Updated User Email" : "Verify User Email"}
          subtitle={pending.email}
          icon="✉️"
          fields={[{ name: "code", label: "Six-digit email verification code", minLength: 6, maxLength: 6 }]}
          details={<EmailVerificationHelp email={pending.email} onResend={async () => { try { await api.post("/registration/resend", { request_id: pending.request_id }); flash("New code sent."); } catch (error) { flash(errorMessage(error), "error"); } }} />}
          submitLabel={pending.mode === "email" ? "Verify Email" : "Verify & Register"}
          onClose={() => setPending(null)}
          onSubmit={async (values) => {
            await api.post("/registration/verify", { request_id: pending.request_id, code: values.code });
            flash(pending.mode === "email" ? "User email verified and updated." : "User email verified and account registered.");
            setPending(null);
          }}
        />
      )}
      {dialog?.type === "edit" && (
        <FormModal
          title="Edit User"
          subtitle={dialog.user.id}
          icon="✏️"
          wide
          fields={fields(dialog.user)}
          submitLabel="Save"
          onClose={close}
          onSubmit={async (values) => {
            const currentEmail = dialog.user.email ?? "";
            if (values.email.toLowerCase() !== currentEmail.toLowerCase()) {
              const ticket = await api.post<{ request_id: string; email: string }>("/registration/email/start", {
                kind: "user", account_id: dialog.user.id, email: values.email,
              });
              await api.put(pathFor(dialog.user), { ...values, email: currentEmail });
              setPending({ ...ticket, mode: "email" });
              flash("Other changes saved. Verify the new email before it replaces the existing address.");
            } else {
              await api.put(pathFor(dialog.user), values);
              flash("User updated.");
            }
          }}
        />
      )}
      {dialog?.type === "password" && (
        <FormModal
          title="Set Password"
          subtitle={dialog.user.id}
          icon="🔒"
          tone="ember"
          fields={[PASSWORD]}
          submitLabel="Save"
          onClose={close}
          onSubmit={async (values) => {
            const path = `${pathFor(dialog.user)}/password`;
            flash((await api.put<Message>(path, values)).message);
          }}
        />
      )}
      {dialog?.type === "remove" && (
        <ConfirmModal
          title="Remove User"
          message={`Remove ${dialog.user.name} (${dialog.user.id})? This cannot be undone.`}
          icon="🎓"
          onClose={close}
          onConfirm={async () => {
            flash((await api.delete<Message>(pathFor(dialog.user))).message);
          }}
        />
      )}
    </TableCard>
  );
}
