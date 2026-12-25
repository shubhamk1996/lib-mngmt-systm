import type { ReactNode } from "react";

type Tone = "active" | "returned" | "issued" | "overdue";

export function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export function LoanStatusBadge({ status }: { status: string | null }) {
  return <Badge tone={status === "Issued" ? "issued" : "returned"}>{status ?? "N/A"}</Badge>;
}
