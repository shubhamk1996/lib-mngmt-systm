"use client";

import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from "chart.js";
import { type ReactNode, useState } from "react";
import { Bar, Doughnut, Line } from "react-chartjs-2";

import { DataTable } from "@/components/ui/DataTable";
import { useApi } from "@/hooks/useApi";
import { dateBucket } from "@/lib/format";
import type { Analytics } from "@/types/library";

ChartJS.register(
  ArcElement,
  BarElement,
  CategoryScale,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
);

const COLORS = { gold: "#ee7c14", ember: "#e0451c", forest: "#3f8f5c", info: "#3c6ea5" };
const BASE = { responsive: true, maintainAspectRatio: false };
const NO_LEGEND = { ...BASE, plugins: { legend: { display: false } } };

const RANGES = [
  ["1d", "1 Day"],
  ["7d", "7 Days"],
  ["1m", "1 Month"],
  ["3m", "3 Months"],
  ["6m", "6 Months"],
  ["1y", "1 Year"],
];

function ChartCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="card chart-card">
      <h3>{title}</h3>
      <div style={{ position: "relative", height: 240 }}>{children}</div>
    </div>
  );
}

const bar = (label: string, labels: string[], values: number[], color: string) => ({
  labels,
  datasets: [{ label, data: values, backgroundColor: color, borderRadius: 4 }],
});

export function AnalyticsPanel() {
  const [range, setRange] = useState("6m");
  const { data, error } = useApi<Analytics>(`/analytics?range=${range}`);
  const picker = (
    <div className="input-group range-picker">
      <label htmlFor="range">Duration</label>
      <select id="range" value={range} onChange={(event) => setRange(event.target.value)}>
        {RANGES.map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
    </div>
  );
  if (!data) {
    return (
      <>
        {picker}
        <p className="field-hint">{error ?? "Loading…"}</p>
      </>
    );
  }

  const { circulation_trend: trend, fines_trend: fines, status_breakdown: status } = data;
  const books = data.branch_books;
  const members = data.branch_users;

  return (
    <>
      {picker}
      <div className="content-grid split-even">
        <ChartCard title="📈 Circulation Trend">
          <Line
            options={NO_LEGEND}
            data={{
              labels: trend.labels.map(dateBucket),
              datasets: [
                {
                  label: "Books Issued",
                  data: trend.values,
                  borderColor: COLORS.gold,
                  backgroundColor: "rgba(238,124,20,0.15)",
                  tension: 0.3,
                  fill: true,
                },
              ],
            }}
          />
        </ChartCard>
        <ChartCard title="₹ Fines Collected">
          <Bar options={NO_LEGEND} data={bar("Fines (₹)", fines.labels.map(dateBucket), fines.values, COLORS.ember)} />
        </ChartCard>
      </div>
      <div className="content-grid split-even">
        <ChartCard title="📊 Transaction Status">
          <Doughnut
            options={BASE}
            data={{
              labels: Object.keys(status),
              datasets: [
                { data: Object.values(status), backgroundColor: [COLORS.forest, COLORS.info] },
              ],
            }}
          />
        </ChartCard>
        <ChartCard title="🏢 Books by Branch">
          <Bar
            options={NO_LEGEND}
            data={bar("Books", Object.keys(books), Object.values(books), COLORS.info)}
          />
        </ChartCard>
      </div>
      <div className="content-grid split-even">
        <ChartCard title="🎓 Users by Sub-course">
          <Bar
            options={NO_LEGEND}
            data={bar("Users", Object.keys(members), Object.values(members), COLORS.forest)}
          />
        </ChartCard>
        <div className="card">
          <h3>🏆 Top 5 Most Borrowed Books</h3>
          <DataTable
            rows={data.top_books}
            rowKey={(book) => book.book_id}
            emptyText="No borrowing data yet."
            columns={[
              { header: "Book ID", cell: (b) => b.book_id, className: "mono" },
              { header: "Title", cell: (b) => b.title },
              { header: "Times", cell: (b) => b.count },
            ]}
          />
        </div>
      </div>
    </>
  );
}
