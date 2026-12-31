"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import { FormModal } from "@/components/ui/FormModal";
import { StatCard } from "@/components/ui/StatCard";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { dateOnly, rupees } from "@/lib/format";
import type { Dashboard, Loan, Message } from "@/types/library";

import { PayFineModal } from "./PayFineModal";

export function MyActivityPanel() {
  const { data, error, isLoading } = useApi<Dashboard>("/me/dashboard", 30000);
  const [paying, setPaying] = useState<Loan | null>(null);
  const [isChanging, setChanging] = useState(false);
  const flash = useFlash();

  const loans = data?.loans ?? [];
  const active = loans.filter((l) => l.status === "Issued");
  const overdue = active.filter((l) => l.days_overdue > 0);
  const waiting = (id: string) =>
    data?.payments.some((p) => p.loan_id === id && p.status === "Submitted");

  return (
    <>
      <div className="stats-grid">
        <StatCard icon="📤" tone="info" value={active.length} label="Books Issued" />
        <StatCard icon="⏳" tone="ember" value={overdue.length} label="Overdue" />
        <StatCard icon="₹" tone="ember" value={rupees(data?.pending_fine)} label="Fine to Pay" />
        <StatCard icon="⏱" value={rupees(data?.accruing_fine)} label="Fine on Unreturned" />
      </div>
      <TableCard
        title="My Books"
        actions={
          <Button className="btn-inline" onClick={() => setChanging(true)}>
            Change Password
          </Button>
        }
      >
        <DataTable
          rows={loans}
          rowKey={(l) => l.id}
          emptyText="You have not issued any books yet."
          isLoading={isLoading}
          error={error}
          columns={[
            { header: "Book", cell: (l) => l.book_title },
            { header: "Issued", cell: (l) => dateOnly(l.issue_date) },
            { header: "Due", cell: (l) => dateOnly(l.due_date) },
            { header: "Returned", cell: (l) => dateOnly(l.return_date) },
            {
              header: "Status",
              cell: (l) => (
                <Badge
                  tone={l.days_overdue ? "overdue" : l.status === "Issued" ? "issued" : "returned"}
                >
                  {l.days_overdue ? `${l.days_overdue} days overdue` : l.status}
                </Badge>
              ),
            },
            {
              header: "Fine",
              cell: (l) => rupees(l.status === "Issued" ? l.fine_estimate : l.fine_amount),
            },
            {
              header: "Payment",
              cell: (l) => {
                if (l.status === "Issued") return l.fine_estimate ? "Return book to pay" : "—";
                if (!l.fine_amount) return "—";
                if (l.fine_paid) return "Paid ✓";
                if (waiting(l.id)) return "Awaiting verification";
                return (
                  <Button variant="edit" onClick={() => setPaying(l)}>
                    Pay Fine
                  </Button>
                );
              },
            },
          ]}
        />
      </TableCard>
      {paying && <PayFineModal loan={paying} onClose={() => setPaying(null)} />}
      {isChanging && (
        <FormModal
          title="Change Password"
          icon="🔒"
          fields={[
            { name: "current", label: "Current Password", type: "password" },
            { name: "password", label: "New Password", type: "password", minLength: 6 },
          ]}
          submitLabel="Save"
          onClose={() => setChanging(false)}
          onSubmit={async (values) => {
            flash((await api.put<Message>("/me/password", values)).message);
          }}
        />
      )}
    </>
  );
}
