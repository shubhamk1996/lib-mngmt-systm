"use client";

import { useFlash } from "@/components/ui/Flash";
import { FormModal } from "@/components/ui/FormModal";
import { api } from "@/lib/api";
import { rupees } from "@/lib/format";
import type { Loan, Message } from "@/types/library";

export function ReturnDialog({ loan, onClose }: { loan: Loan; onClose: () => void }) {
  const flash = useFlash();
  const fine = loan.fine_estimate;
  return (
    <FormModal
      title="Return Book"
      subtitle={`"${loan.book_title}" from ${loan.user_name}. Fine: ${rupees(fine)}`}
      icon="🔄"
      fields={
        fine
          ? [
              {
                name: "collected",
                label: "Fine",
                options: [
                  { value: "yes", label: `Collected ${rupees(fine)} in cash` },
                  { value: "no", label: "Not collected (user pays later)" },
                ],
              },
            ]
          : []
      }
      submitLabel="Confirm Return"
      onClose={onClose}
      onSubmit={async ({ collected }) => {
        const body = { loan_id: loan.id, fine_collected: collected === "yes" };
        flash((await api.post<Message>("/loans/return", body)).message);
      }}
    />
  );
}
