"use client";

import { useState } from "react";

/** Client-side text filter over the chosen fields of each row. */
export function useSearch<T>(rows: T[] | null, fields: (keyof T)[]) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase();
  const filtered = (rows ?? []).filter(
    (row) =>
      !term || fields.some((field) => String(row[field] ?? "").toLowerCase().includes(term)),
  );
  return { query, setQuery, filtered };
}
