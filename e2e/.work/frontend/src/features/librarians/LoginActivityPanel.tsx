"use client";

import { Badge } from "@/components/ui/Badge";
import { DataTable } from "@/components/ui/DataTable";
import { SearchInput } from "@/components/ui/SearchInput";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { useSearch } from "@/hooks/useSearch";
import { dateTime } from "@/lib/format";
import type { LoginLog } from "@/types/library";

const REFRESH_MS = 4000;

export function LoginActivityPanel() {
  const { data, error, isLoading } = useApi<LoginLog[]>("/login-activity", REFRESH_MS);
  const { query, setQuery, filtered } = useSearch(data, ["librarian_id", "librarian_name"]);

  return (
    <TableCard
      title={
        <>
          Login &amp; Logout Activity{" "}
          <span style={{ color: error ? "var(--danger)" : "var(--forest)", fontSize: 12 }}>
            ● Live
          </span>
        </>
      }
      actions={<SearchInput value={query} onChange={setQuery} placeholder="Search ID or name…" />}
    >
      <DataTable
        rows={filtered}
        rowKey={(log) => log.id}
        emptyText="No logins recorded yet."
        isLoading={isLoading}
        columns={[
          { header: "Librarian ID", cell: (log) => log.librarian_id, className: "mono" },
          { header: "Name", cell: (log) => log.librarian_name },
          { header: "Login Time", cell: (log) => dateTime(log.login_time) },
          { header: "Logout Time", cell: (log) => dateTime(log.logout_time) },
          {
            header: "Status",
            cell: (log) => (
              <Badge tone={log.logout_time ? "overdue" : "active"}>
                {log.logout_time ? "Offline" : "Active"}
              </Badge>
            ),
          },
        ]}
      />
    </TableCard>
  );
}
