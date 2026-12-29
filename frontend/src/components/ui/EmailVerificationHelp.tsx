"use client";

import { useState } from "react";

type Props = {
  email: string;
  onResend: () => Promise<void>;
};

export function EmailVerificationHelp({ email, onResend }: Props) {
  const [resending, setResending] = useState(false);

  async function resend() {
    if (resending) return;
    setResending(true);
    try {
      await onResend();
    } finally {
      setResending(false);
    }
  }

  return (
    <div className="otp-help">
      <div className="otp-help-heading">Check your inbox</div>
      <p>We sent a six-digit verification code to <strong>{email}</strong>.</p>
      <p className="otp-help-note">The code expires in 10 minutes. Check your spam folder if it has not arrived.</p>
      <button className="otp-resend-btn" type="button" disabled={resending} onClick={() => void resend()}>
        {resending ? "Sending…" : "↻ Resend verification code"}
      </button>
    </div>
  );
}
