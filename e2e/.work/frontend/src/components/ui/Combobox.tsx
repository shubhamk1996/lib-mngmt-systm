"use client";

import { useId, useState } from "react";

import { useApi } from "@/hooks/useApi";
import { useDebounce } from "@/hooks/useDebounce";
import type { Option } from "@/types/library";

interface Props {
  label: string;
  placeholder: string;
  /** API path that accepts ?q= and returns options. */
  source: string;
  selected: Option | null;
  onSelect: (option: Option | null) => void;
}

/** A searchable drop-down filled from the API. Disabled options show but cannot be picked. */
export function Combobox({ label, placeholder, source, selected, onSelect }: Props) {
  const id = useId();
  const [text, setText] = useState("");
  const [isOpen, setOpen] = useState(false);
  const term = useDebounce(text.trim());
  const { data, error } = useApi<Option[]>(
    isOpen ? `${source}?q=${encodeURIComponent(term)}` : null,
  );

  function pick(option: Option) {
    onSelect(option);
    setText("");
    setOpen(false);
  }

  return (
    <div
      className="input-group combobox"
      onBlur={(event) => !event.currentTarget.contains(event.relatedTarget) && setOpen(false)}
    >
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        role="combobox"
        aria-expanded={isOpen}
        aria-controls={`${id}-list`}
        autoComplete="off"
        placeholder={placeholder}
        value={selected ? selected.label : text}
        onFocus={(event) => {
          event.currentTarget.select();
          setOpen(true);
        }}
        onChange={(event) => {
          onSelect(null);
          setText(event.target.value);
          setOpen(true);
        }}
        onKeyDown={(event) => event.key === "Escape" && setOpen(false)}
      />
      {isOpen && !selected && (
        <ul
          className="combobox-list"
          id={`${id}-list`}
          role="listbox"
          // Keeps focus in the input, so Safari does not close the list before the click.
          onMouseDown={(event) => event.preventDefault()}
        >
          {data?.map((option) => (
            <li key={option.value} role="option" aria-selected={false}>
              <button type="button" disabled={option.disabled} onClick={() => pick(option)}>
                {option.label}
              </button>
            </li>
          ))}
          {!data?.length && <li className="field-hint">{error ?? (data ? "No match" : "…")}</li>}
        </ul>
      )}
    </div>
  );
}
