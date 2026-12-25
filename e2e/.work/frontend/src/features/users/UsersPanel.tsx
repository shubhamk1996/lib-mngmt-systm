"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { ConfirmModal } from "@/components/ui/ConfirmModal";
import { type Column, DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import type { FieldConfig } from "@/components/ui/FormField";
import { FormModal } from "@/components/ui/FormModal";
import { SearchInput } from "@/components/ui/SearchInput";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { useSearch } from "@/hooks/useSearch";
import { api } from "@/lib/api";
import { orDash } from "@/lib/format";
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
  { name: "prn", maxLength: 50, label: "PRN / Employee ID", defaultValue: user?.prn ?? "" },
  { name: "name", maxLength: 150, label: "Full Name", defaultValue: user?.name ?? "" },
  { name: "email", maxLength: 150, label: "Email", type: "email", defaultValue: user?.email ?? "" },
  {
    name: "course",
    maxLength: 100,
    label: "Course",
    placeholder: "e.g. Diploma, B.Tech",
    defaultValue: user?.course ?? "",
  },
  {
    name: "subcourse",
    maxLength: 100,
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
  {
    name: "contact",
    maxLength: 20,
    label: "Contact No.",
    optional: true,
    defaultValue: user?.contact ?? "",
  },
];

type Dialog = { type: "add" } | { type: "edit" | "password" | "remove"; user: User };

const pathFor = (user: User) => `/users/${encodeURIComponent(user.id)}`;

export function UsersPanel() {
  const { data, error, isLoading } = useApi<User[]>("/users");
  const { query, setQuery, filtered } = useSearch(data, ["id", "name", "prn", "user_type"]);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const flash = useFlash();
  const close = () => setDialog(null);

  const columns: Column<User>[] = [
    { header: "User ID", cell: (u) => u.id, className: "mono" },
    { header: "User Type", cell: (u) => u.user_type },
    { header: "PRN / Emp ID", cell: (u) => u.prn, className: "mono" },
    { header: "Name", cell: (u) => <UserLink id={u.id} name={u.name} /> },
    { header: "Course", cell: (u) => orDash(u.course) },
    { header: "Sub-course", cell: (u) => orDash(u.subcourse) },
    { header: "Year", cell: (u) => orDash(u.year) },
    {
      header: "Action",
      cell: (user) => (
        <div className="row-actions">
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
      {dialog?.type === "add" && (
        <FormModal
          title="User Registration"
          subtitle="Register a student or staff member."
          icon="🎓"
          wide
          fields={[{ name: "id", maxLength: 50, label: "User ID" }, ...fields(), PASSWORD]}
          submitLabel="+ Register User"
          onClose={close}
          onSubmit={async (values) => {
            await api.post("/users", values);
            flash("User registered.");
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
            await api.put(pathFor(dialog.user), values);
            flash("User updated.");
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
