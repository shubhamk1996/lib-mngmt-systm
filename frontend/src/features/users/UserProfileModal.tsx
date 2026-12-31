"use client";

import { LoanStatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { DataTable } from "@/components/ui/DataTable";
import { Modal } from "@/components/ui/Modal";
import { useApi } from "@/hooks/useApi";
import { dateOnly, orDash, rupees } from "@/lib/format";
import type { UserProfile } from "@/types/library";

interface Props {
  userId: string;
  onClose: () => void;
}

export function UserProfileModal({ userId, onClose }: Props) {
  const path = `/users/${encodeURIComponent(userId)}/profile`;
  const { data, error, isLoading } = useApi<UserProfile>(path);
  const user = data?.user;
  const summary = data?.summary;

  return (
    <Modal
      wide
      title={user?.name ?? (error ? "User Not Found" : "Loading…")}
      subtitle={user ? `${user.id} · ${user.prn ?? ""}` : undefined}
      icon="👤"
      tone="info"
      onClose={onClose}
    >
      <div className="modal-scroll">
      {user && summary && (
        <>
          <div className="profile-info-grid">
            {[
              ["User Type", user.user_type],
              ["Course", user.course],
              ["Sub-course", user.subcourse],
              ["Year", user.year],
              ["Contact", user.contact],
              ["Email", user.email],
            ].map(([label, value]) => (
              <div key={label}>
                <span>{label}</span>
                <p>{orDash(value)}</p>
              </div>
            ))}
          </div>
          <div className="profile-summary-row">
            {[
              ["Total Transactions", summary.total_transactions],
              ["Currently Issued", summary.currently_issued],
              ["Total Fines", rupees(summary.total_fine_paid)],
            ].map(([label, value]) => (
              <div key={label} className="profile-chip">
                <h4>{value}</h4>
                <span>{label}</span>
              </div>
            ))}
          </div>
        </>
      )}
      <h4 className="profile-subheading">Transaction History</h4>
      <div className="profile-txn-scroll">
        <DataTable
          rows={data?.transactions ?? []}
          rowKey={(loan) => loan.id}
          emptyText="No transaction history yet."
          isLoading={isLoading}
          error={error}
          columns={[
            { header: "User ID", cell: (loan) => loan.user_id, className: "mono" },
            { header: "Book", cell: (loan) => loan.book_title },
            { header: "Issued", cell: (loan) => dateOnly(loan.issue_date) },
            { header: "Due", cell: (loan) => dateOnly(loan.due_date) },
            { header: "Returned", cell: (loan) => dateOnly(loan.return_date) },
            { header: "Status", cell: (loan) => <LoanStatusBadge status={loan.status} /> },
            { header: "Fine", cell: (loan) => rupees(loan.fine_amount) },
          ]}
        />
      </div>
      </div>
      <div className="modal-actions">
        <Button variant="cancel" onClick={onClose}>
          Close
        </Button>
      </div>
    </Modal>
  );
}
