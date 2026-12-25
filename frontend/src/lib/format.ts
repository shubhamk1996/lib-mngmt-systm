export const rupees = (value: number | null | undefined) => `₹${value ?? 0}`;

export const orDash = (value: string | null | undefined) => value || "—";

export const dateTime = (value: string | null) =>
  value ? value.replace("T", " ").slice(0, 19) : "—";

export const errorMessage = (error: unknown) =>
  error instanceof Error ? error.message : "Something went wrong.";
