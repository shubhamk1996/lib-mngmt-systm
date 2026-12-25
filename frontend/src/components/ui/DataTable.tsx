"use client";

import { type ReactNode, useState } from "react";

const PAGE_SIZE = 10;

export interface Column<T> {
  header: string;
  cell: (row: T) => ReactNode;
  className?: string;
}

interface Props<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string | number;
  emptyText: string;
  isLoading?: boolean;
  error?: string | null;
  /** Wrap cell text instead of scrolling sideways. */
  fit?: boolean;
}

export function DataTable<T>(props: Props<T>) {
  const { columns, rows, rowKey, emptyText, isLoading, error, fit } = props;
  const status = error ?? (isLoading ? "Loading…" : rows.length === 0 ? emptyText : null);

  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const current = Math.min(page, pages - 1);
  const visible = rows.slice(current * PAGE_SIZE, (current + 1) * PAGE_SIZE);

  return (
    <div className={fit ? "table-fit" : "table-scroll"}>
      <table className={`data-table ${fit ? "txn-table" : ""}`}>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.header}>{column.header}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {visible.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map((column) => (
                <td key={column.header} data-label={column.header} className={column.className}>
                  {column.cell(row)}
                </td>
              ))}
            </tr>
          ))}
          {status && (
            <tr>
              <td colSpan={columns.length} className="empty-row">
                {status}
              </td>
            </tr>
          )}
        </tbody>
      </table>
      {pages > 1 && (
        <nav className="pager" aria-label="Pagination">
          <span>
            Page {current + 1} of {pages} · {rows.length} records
          </span>
          <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>
            Previous
          </button>
          <button type="button" disabled={current === pages - 1} onClick={() => setPage(current + 1)}>
            Next
          </button>
        </nav>
      )}
    </div>
  );
}
