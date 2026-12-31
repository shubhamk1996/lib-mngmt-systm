"use client";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DataTable } from "@/components/ui/DataTable";
import { useFlash } from "@/components/ui/Flash";
import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { dateOnly, errorMessage, rupees } from "@/lib/format";
import type { Loan, Message, Payment } from "@/types/library";

const TONES = { Submitted: "issued", Verified: "returned", Rejected: "overdue" } as const;

export function PaymentsPanel() {
  const payments = useApi<Payment[]>("/fines/payments", 15000);
  const unpaid = useApi<Loan[]>("/fines/unpaid", 15000);
  const flash = useFlash();

  async function act(path: string, body?: unknown) {
    try {
      flash((await api.post<Message>(path, body)).message);
    } catch (error) {
      flash(errorMessage(error), "error");
    }
  }

  return (
    <>
      <TableCard title="Online Payments">
        <p className="field-hint">
          Check the reference number in your bank or UPI statement before you verify.
        </p>
        <DataTable
          rows={payments.data ?? []}
          rowKey={(p) => p.id}
          emptyText="No payments yet."
          isLoading={payments.isLoading}
          error={payments.error}
          columns={[
            { header: "Date", cell: (p) => dateOnly(p.created_at) },
            { header: "User ID", cell: (p) => p.user_id, className: "mono" },
            { header: "Name", cell: (p) => p.user_name },
            { header: "Amount", cell: (p) => rupees(p.amount) },
            { header: "Method", cell: (p) => p.method },
            { header: "Reference", cell: (p) => p.reference || "—", className: "mono" },
            { header: "Status", cell: (p) => <Badge tone={TONES[p.status]}>{p.status}</Badge> },
            {
              header: "Action",
              cell: (p) =>
                p.status === "Submitted" && (
                  <div className="row-actions">
                    <Button
                      variant="edit"
                      onClick={() => act(`/fines/payments/${p.id}`, { approve: true })}
                    >
                      Verify
                    </Button>
                    <Button
                      variant="remove"
                      onClick={() => act(`/fines/payments/${p.id}`, { approve: false })}
                    >
                      Reject
                    </Button>
                  </div>
                ),
            },
          ]}
        />
      </TableCard>
      <TableCard title="Unpaid Fines">
        <DataTable
          rows={unpaid.data ?? []}
          rowKey={(l) => l.id}
          emptyText="No unpaid fines."
          isLoading={unpaid.isLoading}
          error={unpaid.error}
          columns={[
            { header: "User ID", cell: (l) => l.user_id, className: "mono" },
            { header: "Name", cell: (l) => l.user_name },
            { header: "Book", cell: (l) => l.book_title },
            { header: "Returned", cell: (l) => dateOnly(l.return_date) },
            { header: "Fine", cell: (l) => rupees(l.fine_amount) },
            {
              header: "Action",
              cell: (l) => (
                <Button variant="edit" onClick={() => act(`/fines/${l.id}/cash`)}>
                  Cash Received
                </Button>
              ),
            },
          ]}
        />
      </TableCard>
    </>
  );
}
