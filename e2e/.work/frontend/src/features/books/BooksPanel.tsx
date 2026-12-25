"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { type Column, DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import type { FieldConfig } from "@/components/ui/FormField";
import { FormModal } from "@/components/ui/FormModal";
import { SearchInput } from "@/components/ui/SearchInput";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { useSearch } from "@/hooks/useSearch";
import { api } from "@/lib/api";
import { BRANCH_OPTIONS } from "@/lib/options";
import type { Book, Message } from "@/types/library";

const ADD_FIELDS: FieldConfig[] = [
  { name: "id", maxLength: 50, label: "Book ID / ISBN", placeholder: "e.g. BK-1091" },
  { name: "title", maxLength: 255, label: "Book Title", placeholder: "e.g. Applied Mathematics" },
  { name: "author", maxLength: 255, label: "Author", placeholder: "e.g. Dr. A. P. Godse" },
  { name: "branch_code", label: "Branch", options: BRANCH_OPTIONS },
  { name: "copies", label: "Total Copies", type: "number", min: 1, defaultValue: "10" },
];

export function BooksPanel() {
  const { data, error, isLoading } = useApi<Book[]>("/books");
  const { query, setQuery, filtered } = useSearch(data, ["id", "title", "author"]);
  const [isAdding, setAdding] = useState(false);
  const [removing, setRemoving] = useState<Book | null>(null);
  const [editing, setEditing] = useState<Book | null>(null);
  const flash = useFlash();

  const columns: Column<Book>[] = [
    { header: "Book ID", cell: (book) => book.id, className: "mono" },
    { header: "Title", cell: (book) => book.title },
    { header: "Author", cell: (book) => book.author },
    { header: "Branch", cell: (book) => book.branch_code },
    {
      header: "Available",
      cell: (book) => (
        <Badge tone={book.available_copies > 0 ? "returned" : "overdue"}>
          {book.available_copies}
        </Badge>
      ),
    },
    { header: "Total", cell: (book) => book.total_copies },
    {
      header: "Action",
      cell: (book) => (
        <div className="row-actions">
          <Button variant="edit" onClick={() => setEditing(book)}>
            Edit
          </Button>
          <Button variant="remove" onClick={() => setRemoving(book)}>
            Remove
          </Button>
        </div>
      ),
    },
  ];

  return (
    <TableCard
      title="Book Catalog"
      actions={
        <>
          <SearchInput value={query} onChange={setQuery} placeholder="Search title, ID, author…" />
          <Button className="btn-inline" onClick={() => setAdding(true)}>
            + Add Book
          </Button>
        </>
      }
    >
      <DataTable
        columns={columns}
        rows={filtered}
        rowKey={(book) => book.id}
        emptyText="No books found."
        isLoading={isLoading}
        error={error}
      />

      {isAdding && (
        <FormModal
          title="Add New Book"
          subtitle="Add a new title to the master catalog."
          icon="📚"
          fields={ADD_FIELDS}
          submitLabel="+ Add to Catalog"
          onClose={() => setAdding(false)}
          onSubmit={async (values) => {
            await api.post("/books", { ...values, copies: Number(values.copies) });
            flash("Book added.");
          }}
        />
      )}

      {editing && (
        <FormModal
          title="Edit Book"
          subtitle={editing.id}
          icon="✏️"
          fields={[
            {
              name: "title",
              maxLength: 255,
              label: "Book Title",
              defaultValue: editing.title ?? "",
            },
            { name: "author", maxLength: 255, label: "Author", defaultValue: editing.author ?? "" },
            {
              name: "branch_code",
              label: "Branch",
              options: BRANCH_OPTIONS,
              defaultValue: editing.branch_code ?? "CO",
            },
            {
              name: "total_copies",
              label: "Total Copies",
              type: "number",
              min: 1,
              defaultValue: String(editing.total_copies),
            },
          ]}
          submitLabel="Save"
          onClose={() => setEditing(null)}
          onSubmit={async (values) => {
            await api.put(`/books/${encodeURIComponent(editing.id)}`, {
              ...values,
              total_copies: Number(values.total_copies),
            });
            flash("Book updated.");
          }}
        />
      )}

      {removing && (
        <FormModal
          title="Remove Book Copies"
          subtitle={`"${removing.title}" (${removing.id}): ${removing.available_copies} of ${removing.total_copies} copies are on the shelf. Removing all copies removes the book.`}
          icon="📚"
          tone="ember"
          fields={[
            {
              name: "copies",
              label: "Copies to Remove",
              type: "number",
              min: 1,
              defaultValue: String(Math.max(1, removing.available_copies)),
            },
          ]}
          submitLabel="Remove"
          onClose={() => setRemoving(null)}
          onSubmit={async ({ copies }) => {
            const path = `/books/${encodeURIComponent(removing.id)}?copies=${Number(copies)}`;
            flash((await api.delete<Message>(path)).message);
          }}
        />
      )}
    </TableCard>
  );
}
