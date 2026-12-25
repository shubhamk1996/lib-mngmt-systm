interface Props {
  icon: string;
  tone?: "ember" | "forest" | "info";
  value: number | string;
  label: string;
}

export function StatCard({ icon, tone = undefined, value, label }: Props) {
  return (
    <div className="stat-card">
      <div className={`label-plate ${tone ?? ""}`}>{icon}</div>
      <div>
        <h3>{value}</h3>
        <p>{label}</p>
      </div>
    </div>
  );
}
