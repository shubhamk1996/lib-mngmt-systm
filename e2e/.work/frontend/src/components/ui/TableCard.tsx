import type { ReactNode } from "react";

interface Props {
  title: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
}

export function TableCard({ title, actions, children }: Props) {
  return (
    <div className="card table-card full-width">
      <div className="table-header">
        <h3 style={{ marginBottom: 0 }}>{title}</h3>
        <div className="table-header-right">{actions}</div>
      </div>
      {children}
    </div>
  );
}
