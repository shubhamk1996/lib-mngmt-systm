import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import ts from "typescript";

// Execute the production helper on Node 20+ without adding a test dependency.
const source = readFileSync(new URL("../src/lib/format.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
});
const { dateOnly, dateTime, dateInputValue, dateBucket } = await import(
  "data:text/javascript;base64," + Buffer.from(outputText).toString("base64")
);

test("date-only formatting, leap years and missing values", () => {
  assert.equal(dateOnly("2026-12-31"), "31/12/2026");
  assert.equal(dateOnly("2026-01-02T23:59:59.999Z"), "02/01/2026");
  assert.equal(dateOnly("2024-02-29"), "29/02/2024");
  assert.equal(dateOnly("2026-02-29"), "—");
  assert.equal(dateOnly(null), "—");
  assert.equal(dateOnly("invalid"), "—");
});
test("date-times retain the supplied calendar date, time and seconds", () => {
  assert.equal(dateTime("2026-12-31T00:05:08"), "31/12/2026 12:05:08 AM");
  assert.equal(dateTime("2026-12-31T12:05:08"), "31/12/2026 12:05:08 PM");
  assert.equal(dateTime("2026-12-31 23:45:10"), "31/12/2026 11:45:10 PM");
  assert.equal(dateTime("2026-12-31T03:05"), "31/12/2026 03:05 AM");
  assert.equal(dateTime(null), "—");
});
test("native inputs remain ISO and monthly chart labels do not invent a day", () => {
  assert.equal(dateInputValue(new Date(2026, 11, 31)), "2026-12-31");
  assert.equal(dateBucket("2026-12"), "12/2026");
  assert.equal(dateBucket("2026-12-31"), "31/12/2026");
});
