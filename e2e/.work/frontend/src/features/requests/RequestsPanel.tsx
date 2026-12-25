"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { type Column, DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import type { FieldConfig } from "@/components/ui/FormField";
import { FormModal } from "@/components/ui/FormModal";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { orDash } from "@/lib/format";
import { BRANCH_OPTIONS } from "@/lib/options";
import type { BookRequest, Message } from "@/types/library";

const TONES = {
  Pending: "issued",
  Approved: "active",
  Rejected: "overdue",
  Fulfilled: "returned",
} as const;

const NEXT: Record<BookRequest["status"], string[]> = {
  Pending: ["Approved", "Rejected"],
  Approved: ["Approved", "Fulfilled", "Rejected"],
  Rejected: ["Rejected"],
  Fulfilled: ["Fulfilled"],
};

const remarkField = (name: string, value?: string | null): FieldConfig => ({
  name,
  label: "Remark",
  type: "textarea",
  maxLength: 500,
  optional: true,
  defaultValue: value ?? "",
});

const requestFields = (item?: BookRequest): FieldConfig[] => [
  { name: "title", maxLength: 255, label: "Book Title", defaultValue: item?.title },
  {
    name: "author",
    maxLength: 255,
    label: "Author",
    optional: true,
    defaultValue: item?.author ?? "",
  },
  {
    name: "branch_code",
    label: "Branch",
    options: BRANCH_OPTIONS,
    defaultValue: item?.branch_code,
  },
  {
    name: "copies",
    label: "No. of Copies",
    type: "number",
    min: 1,
    defaultValue: String(item?.copies ?? 1),
  },
  remarkField("librarian_remark", item?.librarian_remark),
];

type Dialog = { type: "add" } | { type: "edit" | "remark" | "decide"; item: BookRequest };

export function RequestsPanel({ role }: { role: "admin" | "librarian" }) {
  const { data, error, isLoading } = useApi<BookRequest[]>("/book-requests", 15000);
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const flash = useFlash();
  const close = () => setDialog(null);
  const isAdmin = role === "admin";

  const columns: Column<BookRequest>[] = [
    { header: "Date", cell: (r) => r.created_at.slice(0, 10) },
    { header: "Book", cell: (r) => `${r.title}${r.author ? ` — ${r.author}` : ""}` },
    { header: "Branch", cell: (r) => r.branch_code },
    { header: "Copies", cell: (r) => r.copies },
    { header: "Librarian", cell: (r) => r.librarian_name },
    { header: "Librarian Remark", cell: (r) => orDash(r.librarian_remark) },
    { header: "Admin Remark", cell: (r) => orDash(r.admin_remark) },
    { header: "Status", cell: (r) => <Badge tone={TONES[r.status]}>{r.status}</Badge> },
    {
      header: "Action",
      cell: (item) =>
        isAdmin ? (
          <Button variant="edit" onClick={() => setDialog({ type: "decide", item })}>
            Update
          </Button>
        ) : (
          <Button
            variant="edit"
            onClick={() => setDialog({ type: item.status === "Pending" ? "edit" : "remark", item })}
          >
            {item.status === "Pending" ? "Edit" : "Remark"}
          </Button>
        ),
    },
  ];

  return (
    <TableCard
      title="New Book Requests"
      actions={
        !isAdmin && (
          <Button className="btn-inline" onClick={() => setDialog({ type: "add" })}>
            + Request Books
          </Button>
        )
      }
    >
      <DataTable
        fit
        columns={columns}
        rows={data ?? []}
        rowKey={(r) => r.id}
        emptyText="No requests yet."
        isLoading={isLoading}
        error={error}
      />
      {(dialog?.type === "add" || dialog?.type === "edit") && (
        <FormModal
          title={dialog.type === "add" ? "Request New Books" : "Edit Request"}
          icon="📝"
          fields={requestFields(dialog.type === "edit" ? dialog.item : undefined)}
          submitLabel={dialog.type === "add" ? "Send to Admin" : "Save"}
          onClose={close}
          onSubmit={async (values) => {
            const body = { ...values, copies: Number(values.copies) };
            const result =
              dialog.type === "add"
                ? await api.post<Message>("/book-requests", body)
                : await api.put<Message>(`/book-requests/${dialog.item.id}`, body);
            flash(result.message);
          }}
        />
      )}
      {dialog?.type === "remark" && (
        <FormModal
          title="Librarian Remark"
          subtitle={dialog.item.title}
          icon="📝"
          fields={[remarkField("remark", dialog.item.librarian_remark)]}
          submitLabel="Save"
          onClose={close}
          onSubmit={async (values) => {
            const path = `/book-requests/${dialog.item.id}/remark`;
            flash((await api.put<Message>(path, values)).message);
          }}
        />
      )}
      {dialog?.type === "decide" && (
        <FormModal
          title="Update Request"
          subtitle={`${dialog.item.title} × ${dialog.item.copies}`}
          icon="✅"
          fields={[
            {
              name: "status",
              label: "Status",
              options: NEXT[dialog.item.status].map((value) => ({ value, label: value })),
            },
            remarkField("remark", dialog.item.admin_remark),
          ]}
          submitLabel="Save"
          onClose={close}
          onSubmit={async (values) => {
            const path = `/book-requests/${dialog.item.id}/decision`;
            flash((await api.post<Message>(path, values)).message);
          }}
        />
      )}
    </TableCard>
  );
}
