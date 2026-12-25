"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { type Column, DataTable } from "@/components/ui/DataTable";
import { SearchInput } from "@/components/ui/SearchInput";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { useDebounce } from "@/hooks/useDebounce";
import { useSearch } from "@/hooks/useSearch";
import type { Loan } from "@/types/library";

import { loanColumns as c } from "./columns";
import { ReturnDialog } from "./ReturnDialog";

interface View {
  label: string;
  emptyText: string;
  include: (loan: Loan) => boolean;
  columns: Column<Loan>[];
}

const VIEWS: View[] = [
  {
    label: "Recent Issue",
    emptyText: "No currently issued books.",
    include: (l) => l.status === "Issued",
    columns: [c.userId, c.user, c.book, c.issued, c.due],
  },
  {
    label: "Recent Return",
    emptyText: "No returned books yet.",
    include: (l) => l.status === "Returned",
    columns: [c.userId, c.user, c.book, c.issued, c.returned, c.fine],
  },
  {
    label: "Due",
    emptyText: "No overdue books. 🎉",
    include: (l) => l.days_overdue > 0,
    columns: [c.userId, c.user, c.book, c.issued, c.due, c.overdue, c.estimate],
  },
];

const HISTORY_COLUMNS = [
  c.userId, c.user, c.bookId, c.book,
  c.issued, c.due, c.returned, c.status, c.fine,
];

export function TransactionRecords() {
  const [view, setView] = useState(VIEWS[0]);
  const [returning, setReturning] = useState<Loan | null>(null);
  const { data, error, isLoading } = useApi<Loan[]>("/loans");
  const { query, setQuery, filtered } = useSearch(data, ["user_id", "user_name", "book_title"]);
  const term = useDebounce(query.trim());
  const history = useApi<Loan[]>(term ? `/loans?search=${encodeURIComponent(term)}` : null);

  return (
    <TableCard
      title="Transaction Records"
      actions={
        <>
          <div className="subtab-switch">
            {VIEWS.map((item) => (
              <button
                key={item.label}
                type="button"
                className={`subtab-btn ${item === view ? "active" : ""}`}
                onClick={() => setView(item)}
              >
                {item.label}
              </button>
            ))}
          </div>
          <SearchInput value={query} onChange={setQuery} placeholder="Search ID, name, book…" />
        </>
      }
    >
      <DataTable
        fit
        columns={
          view.label === "Recent Return"
            ? view.columns
            : [
                ...view.columns,
                {
                  header: "Action",
                  cell: (loan) => (
                    <Button variant="edit" onClick={() => setReturning(loan)}>
                      Return
                    </Button>
                  ),
                },
              ]
        }
        rows={filtered.filter(view.include)}
        rowKey={(loan) => loan.id}
        emptyText={view.emptyText}
        isLoading={isLoading}
        error={error}
      />
      {term && !!history.data?.length && (
        <div className="full-history-panel">
          <div className="full-history-header">
            <h4>
              Full Transaction History <span>for “{term}”</span>
            </h4>
            <span className="field-hint">{history.data.length} record(s)</span>
          </div>
          <DataTable
            fit
            columns={HISTORY_COLUMNS}
            rows={history.data}
            rowKey={(loan) => loan.id}
            emptyText="No records."
          />
        </div>
      )}
      {returning && <ReturnDialog loan={returning} onClose={() => setReturning(null)} />}
    </TableCard>
  );
}
