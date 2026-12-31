"use client";

import { useState } from "react";

/** Client-side text filter over the chosen fields of each row. */
export function useSearch<T>(rows: T[] | null, fields: (keyof T | ((row: T) => unknown))[]) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase();
  const filtered = (rows ?? []).filter(
    (row) =>
      !term || fields.some((field) => String((typeof field === "function" ? field(row) : row[field]) ?? "").toLowerCase().includes(term)),
  );
  return { query, setQuery, filtered };
}
