export const rupees = (value: number | null | undefined) => `₹${value ?? 0}`;

export const orDash = (value: string | null | undefined) => value || "—";

/** Format the calendar date sent by the API, without shifting it across time zones. */
export function dateOnly(value: string | null | undefined): string {
  const match = value?.match(/^(\d{4})-(\d{2})-(\d{2})(?:$|[T ])/);
  if (!match) return "—";
  const [, year, month, day] = match;
  const y = Number(year), m = Number(month), d = Number(day);
  const leap = y % 4 === 0 && (y % 100 !== 0 || y % 400 === 0);
  const monthLengths = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  if (y < 1 || m < 1 || m > 12 || d < 1 || d > monthLengths[m - 1]) return "—";
  return `${day}/${month}/${year}`;
}

export function dateTime(value: string | null | undefined): string {
  const day = dateOnly(value);
  if (day === "—") return day;
  const time = value?.match(/[T ](\d{2}):(\d{2})(?::(\d{2}))?/);
  if (!time) return day;
  const [, hours, minutes, seconds] = time;
  const hour = Number(hours);
  if (hour > 23 || Number(minutes) > 59 || (seconds && Number(seconds) > 59)) return day;
  const clock = String(hour % 12 || 12).padStart(2, "0");
  return `${day} ${clock}:${minutes}${seconds ? `:${seconds}` : ""} ${hour < 12 ? "AM" : "PM"}`;
}

/** Local calendar date for native date inputs, which require YYYY-MM-DD. */
export function dateInputValue(value = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${value.getFullYear()}-${pad(value.getMonth() + 1)}-${pad(value.getDate())}`;
}

/** Retain the true granularity of analytics buckets (day or month). */
export function dateBucket(value: string): string {
  const month = value.match(/^(\d{4})-(0[1-9]|1[0-2])$/);
  return month ? `${month[2]}/${month[1]}` : dateOnly(value);
}

export const errorMessage = (error: unknown) =>
  error instanceof Error ? error.message : "Something went wrong.";
