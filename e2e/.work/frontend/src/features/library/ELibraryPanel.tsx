"use client";

import { useState } from "react";

import { TableCard } from "@/components/ui/TableCard";
import { useApi } from "@/hooks/useApi";
import type { Resources } from "@/types/library";

const TABS = [
  { kind: "ebooks", label: "E-Books" },
  { kind: "papers", label: "Research Papers" },
  { kind: "knowledge", label: "Knowledge Books" },
];

export function ELibraryPanel() {
  const [kind, setKind] = useState(TABS[0].kind);
  const { data, error, isLoading } = useApi<Resources>(`/me/resources?kind=${kind}`);

  return (
    <TableCard
      title={data && kind !== "knowledge" ? `E-Library: ${data.topic}` : "E-Library"}
      actions={
        <div className="subtab-switch">
          {TABS.map((tab) => (
            <button
              key={tab.kind}
              type="button"
              className={`subtab-btn ${tab.kind === kind ? "active" : ""}`}
              onClick={() => setKind(tab.kind)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      }
    >
      {isLoading && <p className="field-hint">Searching…</p>}
      {error && <p className="login-error">{error}</p>}
      {data && !data.items.length && <p className="field-hint">Nothing found for this branch.</p>}
      <div className="tile-grid">
        {data?.items.map((item) => (
          <a key={item.url} className="tile" href={item.url} target="_blank" rel="noreferrer">
            <h4>{item.title}</h4>
            <p>{item.authors}</p>
            <span>{item.year} · Open ↗</span>
          </a>
        ))}
      </div>
      <p className="field-hint">Sources: Open Library (books) and arXiv (papers).</p>
    </TableCard>
  );
}
