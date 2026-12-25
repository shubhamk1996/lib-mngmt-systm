import type { Role } from "@/types/library";

const BRANCH_NAMES = {
  CO: "Computer Engineering",
  IT: "Information Technology",
  ME: "Mechanical Engineering",
  CE: "Civil Engineering",
  EE: "Electrical Engineering",
};

export const BRANCH_OPTIONS = Object.entries(BRANCH_NAMES).map(([value, name]) => ({
  value,
  label: `${name} (${value})`,
}));

export const YEAR_OPTIONS = [
  { value: "FY", label: "First Year (FY)" },
  { value: "SY", label: "Second Year (SY)" },
  { value: "TY", label: "Third Year (TY)" },
  { value: "Final", label: "Final Year" },
];

export const SHIFT_OPTIONS = ["Morning", "Evening", "Full Day"].map((value) => ({
  value,
  label: value,
}));

export const USER_TYPE_OPTIONS = ["Student", "Staff"].map((value) => ({ value, label: value }));

export const HOME: Record<Role, string> = {
  admin: "/admin/librarians",
  librarian: "/librarian/circulation",
  user: "/user/activity",
};
