import { type InputHTMLAttributes, useId } from "react";

export interface FieldConfig {
  name: string;
  label: string;
  type?: "text" | "email" | "number" | "password" | "date" | "datetime-local" | "textarea" | "file";
  placeholder?: string;
  options?: { value: string; label: string }[];
  optional?: boolean;
  defaultValue?: string;
  min?: number;
  minLength?: number;
  maxLength?: number;
  accept?: string;
}

type Props = InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string };

// Database column sizes, so typing stops before anything would be cut off.
const LIMITS: Record<string, number> = {
  id: 50, prn: 50, name: 150, email: 150, title: 255, author: 255, course: 100,
  subcourse: 100, language: 50, prize: 200, headline: 500, link: 500, contact: 15,
};

export function TextField({ label, hint, ...props }: Props) {
  const id = useId();
  return (
    <div className="input-group">
      <label htmlFor={id}>{label}</label>
      <input id={id} {...props} maxLength={props.maxLength ?? LIMITS[props.name ?? ""]} />
      {hint !== undefined && <span className="field-hint">{hint}</span>}
    </div>
  );
}

export function FormField({ label, options, optional, ...props }: FieldConfig) {
  const id = useId();
  if (!options && props.type !== "textarea") {
    return <TextField label={label} required={!optional} {...props} />;
  }
  return (
    <div className="input-group">
      <label htmlFor={id}>{label}</label>
      {options ? (
        <select id={id} name={props.name} defaultValue={props.defaultValue}>
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      ) : (
        <textarea
          id={id}
          rows={4}
          name={props.name}
          defaultValue={props.defaultValue}
          maxLength={props.maxLength}
          required={!optional}
        />
      )}
    </div>
  );
}
