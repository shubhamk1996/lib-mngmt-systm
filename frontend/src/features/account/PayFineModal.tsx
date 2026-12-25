"use client";

import { useFlash } from "@/components/ui/Flash";
import { FormModal } from "@/components/ui/FormModal";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { rupees } from "@/lib/format";
import type { Loan, Message, PaymentOptions } from "@/types/library";

export function PayFineModal({ loan, onClose }: { loan: Loan; onClose: () => void }) {
  const flash = useFlash();
  const path = `/me/fines/${encodeURIComponent(loan.id)}/payment-options`;
  const { data, error } = useApi<PaymentOptions>(path);
  const methods = [
    ...(data?.qr ? [{ value: "UPI", label: "UPI" }] : []),
    ...(data?.bank ? [{ value: "Bank", label: "Bank Transfer" }] : []),
  ];

  return (
    <FormModal
      title={`Pay ${rupees(loan.fine_amount)}`}
      subtitle={loan.book_title ?? ""}
      icon="💳"
      details={
        <div className="pay-details">
          {!data && <p className="field-hint">{error ?? "Loading…"}</p>}
          {data?.qr && (
            <>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={data.qr} alt="UPI payment QR code" width={190} height={190} />
              <a href={data.upi_link ?? ""}>Open UPI app (on phone)</a>
            </>
          )}
          {data?.bank &&
            Object.entries(data.bank).map(([label, value]) => (
              <p key={label}>
                <strong>{label}:</strong> {value}
              </p>
            ))}
          {data && !methods.length && <p>Online payment is not set up. Pay at the desk.</p>}
        </div>
      }
      fields={
        methods.length
          ? [
              { name: "method", label: "Paid using", options: methods },
              { name: "reference", label: "UTR / Transaction Reference No.", minLength: 6 },
            ]
          : []
      }
      submitLabel="I have paid"
      canSubmit={methods.length > 0}
      onClose={onClose}
      onSubmit={async (values) => {
        const body = { loan_id: loan.id, ...values };
        flash((await api.post<Message>("/me/payments", body)).message);
      }}
    />
  );
}
