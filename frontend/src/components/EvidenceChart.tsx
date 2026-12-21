import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState } from "./ui";

export function EvidenceChart({ results }: { results: Record<string, number> }) {
  const data = Object.entries(results).map(([status, count]) => ({ status, count }));
  if (!data.length) return <EmptyState title="No result distribution yet" detail="Run a local verification to render evidence-backed result counts."/>;
  return <div className="evidence-chart" aria-label="Latest verification result distribution"><ResponsiveContainer width="100%" height={220}><BarChart data={data} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="status" tick={{ fontSize: 11 }}/><YAxis allowDecimals={false} tick={{ fontSize: 11 }}/><Tooltip cursor={{ fill: "var(--surface-raised)" }}/><Bar dataKey="count" fill="var(--accent)" radius={[4, 4, 0, 0]}/></BarChart></ResponsiveContainer><small>Counts are from the latest stored verification only; this is not a security score.</small></div>;
}
