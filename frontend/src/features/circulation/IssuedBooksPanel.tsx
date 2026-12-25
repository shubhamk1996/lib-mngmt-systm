"use client";

import { DataTable } from "@/components/ui/DataTable";
import { SearchInput } from "@/components/ui/SearchInput";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { useSearch } from "@/hooks/useSearch";
import type { Loan } from "@/types/library";

import { loanColumns as c } from "./columns";

export function IssuedBooksPanel() {
  const { data, error, isLoading } = useApi<Loan[]>("/loans");
  const issued = data?.filter((loan) => loan.status === "Issued") ?? null;
  const { query, setQuery, filtered } = useSearch(issued, ["user_id", "prn", "book_title", "user_name"]);

  return (
    <TableCard
      title="Currently Issued Books"
      actions={<SearchInput value={query} onChange={setQuery} placeholder="Search name, ID, PRN or book…" />}
    >
      <DataTable
        columns={[c.userId, c.prn, c.user, c.book, c.issued, c.due, c.status]}
        rows={filtered}
        rowKey={(loan) => loan.id}
        emptyText="No books are currently issued."
        isLoading={isLoading}
        error={error}
      />
    </TableCard>
  );
}
