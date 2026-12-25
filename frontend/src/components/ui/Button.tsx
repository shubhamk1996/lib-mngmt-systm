import type { ButtonHTMLAttributes } from "react";

const VARIANTS = {
  primary: "btn btn-primary",
  issue: "btn btn-issue",
  return: "btn btn-return",
  danger: "btn btn-danger",
  cancel: "modal-cancel-btn",
  edit: "edit-btn",
  remove: "delete-btn",
  link: "student-name-link",
};

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: keyof typeof VARIANTS };

export function Button({ variant = "primary", className = "", type = "button", ...props }: Props) {
  return <button type={type} className={`${VARIANTS[variant]} ${className}`} {...props} />;
}
