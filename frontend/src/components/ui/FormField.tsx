import { type ChangeEvent, type InputHTMLAttributes, useEffect, useId, useMemo, useState } from "react";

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
  preview?: boolean;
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

function PreviewFileField({ label, optional, ...props }: FieldConfig) {
  const id = useId();
  const [file, setFile] = useState<File | null>(null);
  const url = useMemo(() => file ? URL.createObjectURL(file) : null, [file]);

  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);

  function change(event: ChangeEvent<HTMLInputElement>) {
    setFile(event.currentTarget.files?.[0] ?? null);
  }

  return (
    <div className="input-group">
      <label htmlFor={id}>{label}</label>
      <input id={id} type="file" name={props.name} accept={props.accept} required={!optional} onChange={change} />
      {file && (
        <div className="feed-file-card">
          <div className="feed-file-toolbar">
            <div className="feed-file-label">
              <strong>📄 {file.name}</strong>
              <span>{(file.size / (1024 * 1024)).toFixed(2)} MB · Selected PDF preview</span>
            </div>
            {url && <a href={url} target="_blank" rel="noopener noreferrer">Open PDF ↗</a>}
          </div>
          {file.type === "application/pdf" && url && (
            <iframe className="feed-pdf-frame" title={`Preview of ${file.name}`} src={url} loading="lazy" />
          )}
        </div>
      )}
    </div>
  );
}

export function FormField({ label, options, optional, preview, ...props }: FieldConfig) {
  const id = useId();
  if (preview && props.type === "file") {
    return <PreviewFileField label={label} optional={optional} {...props} />;
  }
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
