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
import type { Message, Newspaper } from "@/types/library";

const fields = (paper?: Newspaper | null): FieldConfig[] => [
  { name: "name", maxLength: 150, label: "Newspaper Name", defaultValue: paper?.name },
  {
    name: "language",
    maxLength: 50,
    label: "Language",
    defaultValue: paper?.language ?? "English",
  },
  {
    name: "published_on",
    label: "Date",
    type: "date",
    defaultValue: paper?.published_on ?? new Date().toLocaleDateString("en-CA"),
  },
  {
    name: "headline",
    label: "Headlines / Summary",
    type: "textarea",
    maxLength: 500,
    optional: true,
    defaultValue: paper?.headline ?? "",
  },
  {
    name: "link",
    maxLength: 500,
    label: "E-paper Link (https://…)",
    optional: true,
    defaultValue: paper?.link ?? "",
  },
];

export function NewspapersPanel({ canEdit = false }: { canEdit?: boolean }) {
  const { data, error, isLoading } = useApi<Newspaper[]>("/newspapers");
  const { query, setQuery, filtered } = useSearch(data, ["name", "language", "published_on"]);
  // undefined: closed, null: adding
  const [editing, setEditing] = useState<Newspaper | null | undefined>(undefined);
  const [removing, setRemoving] = useState<Newspaper | null>(null);
  const flash = useFlash();

  const columns: Column<Newspaper>[] = [
    { header: "Date", cell: (p) => p.published_on },
    { header: "Newspaper", cell: (p) => p.name },
    { header: "Language", cell: (p) => p.language },
    { header: "Headlines", cell: (p) => orDash(p.headline) },
    {
      header: "Read",
      cell: (p) =>
        p.link ? (
          <a href={p.link} target="_blank" rel="noreferrer">
            Open ↗
          </a>
        ) : (
          "At library"
        ),
    },
  ];
  if (canEdit) {
    columns.push({
      header: "Action",
      cell: (paper) => (
        <div className="row-actions">
          <Button variant="edit" onClick={() => setEditing(paper)}>
            Edit
          </Button>
          <Button variant="remove" onClick={() => setRemoving(paper)}>
            Remove
          </Button>
        </div>
      ),
    });
  }

  return (
    <TableCard
      title="Newspapers"
      actions={
        <>
          <SearchInput value={query} onChange={setQuery} placeholder="Search name or date…" />
          {canEdit && (
            <Button className="btn-inline" onClick={() => setEditing(null)}>
              + Add Newspaper
            </Button>
          )}
        </>
      }
    >
      <DataTable
        fit
        columns={columns}
        rows={filtered}
        rowKey={(p) => p.id}
        emptyText="No newspapers added yet."
        isLoading={isLoading}
        error={error}
      />
      {editing !== undefined && (
        <FormModal
          title={editing ? "Edit Newspaper" : "Add Newspaper"}
          icon="📰"
          fields={fields(editing)}
          submitLabel="Save"
          onClose={() => setEditing(undefined)}
          onSubmit={async (values) => {
            const result = editing
              ? await api.put<Message>(`/newspapers/${editing.id}`, values)
              : await api.post<Message>("/newspapers", values);
            flash(result.message);
          }}
        />
      )}
      {removing && (
        <ConfirmModal
          title="Remove Newspaper"
          message={`Remove ${removing.name} (${removing.published_on})?`}
          icon="📰"
          onClose={() => setRemoving(null)}
          onConfirm={async () => {
            flash((await api.delete<Message>(`/newspapers/${removing.id}`)).message);
          }}
        />
      )}
    </TableCard>
  );
}
