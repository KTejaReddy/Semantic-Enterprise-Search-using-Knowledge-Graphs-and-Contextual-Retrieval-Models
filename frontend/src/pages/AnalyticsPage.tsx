import {
  Activity, BarChart3, FileText, Layers, Network, Search, Users,
} from "lucide-react";
import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { useDashboard } from "@/lib/queries";
import { Badge, PageLoader, StatCard } from "@/components/ui";
import { ENTITY_COLORS, timeAgo } from "@/lib/utils";

const DAY_OPTIONS = [7, 30, 90];

export function AnalyticsPage() {
  const [days, setDays] = useState(30);
  const { data, isLoading } = useDashboard(days);

  if (isLoading) return <PageLoader />;
  const s = data?.summary;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Analytics</h1>
          <p className="mt-1 text-sm text-slate-500">Platform intelligence across knowledge, retrieval and usage.</p>
        </div>
        <div className="flex gap-1 rounded-lg bg-base-800/60 p-1">
          {DAY_OPTIONS.map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-all ${
                days === d ? "bg-brand text-white" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {d}d
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <StatCard label="Documents" value={s?.documents ?? 0} icon={<FileText className="h-5 w-5" />} />
        <StatCard label="Entities" value={s?.entities ?? 0} icon={<Layers className="h-5 w-5 text-accent-pink" />} accent="text-accent-pink" />
        <StatCard label="Relationships" value={s?.relationships ?? 0} icon={<Network className="h-5 w-5 text-accent-cyan" />} accent="text-accent-cyan" />
        <StatCard label="Searches" value={s?.searches ?? 0} icon={<Search className="h-5 w-5 text-accent-emerald" />} accent="text-accent-emerald" sub={`${s?.total_searches ?? 0} all-time`} />
        <StatCard label="Users" value={s?.users ?? 0} icon={<Users className="h-5 w-5 text-accent-amber" />} accent="text-accent-amber" />
        <StatCard label="Processed rate" value={`${s?.processing_rate ?? 0}%`} icon={<Activity className="h-5 w-5 text-accent-red" />} accent="text-accent-red" sub={`${s?.documents_processed ?? 0}/${s?.documents ?? 0} docs`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard title="Documents ingested per day" subtitle={`last ${days} days`}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={(data?.charts.documents_by_day as any[]) ?? []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1a2342" />
              <XAxis dataKey="date" stroke="#475569" fontSize={10} tickFormatter={(v) => v.slice(5)} />
              <YAxis stroke="#475569" fontSize={10} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#0e1428", border: "1px solid #1e2a4d", borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Searches per day" subtitle={`last ${days} days`}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={(data?.charts.searches_by_day as any[]) ?? []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1a2342" />
              <XAxis dataKey="date" stroke="#475569" fontSize={10} tickFormatter={(v) => v.slice(5)} />
              <YAxis stroke="#475569" fontSize={10} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#0e1428", border: "1px solid #1e2a4d", borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="count" fill="#22d3ee" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Documents by category">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={(data?.charts.documents_by_category as any[]) ?? []} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} paddingAngle={3}>
                {(data?.charts.documents_by_category as any[] ?? []).map((e, i) => (
                  <Cell key={i} fill={["#6366f1", "#22d3ee", "#34d399", "#f472b6", "#fbbf24", "#f87171", "#38bdf8", "#c084fc"][i % 8]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "#0e1428", border: "1px solid #1e2a4d", borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Entity distribution">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={(data?.charts.entity_types as any[]) ?? []} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} paddingAngle={3}>
                {(data?.charts.entity_types as any[] ?? []).map((e) => (
                  <Cell key={e.name} fill={ENTITY_COLORS[e.name] ?? "#6366f1"} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "#0e1428", border: "1px solid #1e2a4d", borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-200">Top documents</h2>
            <Badge tone="brand">by coverage</Badge>
          </div>
          <div className="space-y-2">
            {(data?.top_documents ?? []).slice(0, 8).map((d) => (
              <div key={d.id} className="flex items-center gap-3 rounded-lg bg-base-800/40 px-3.5 py-2.5">
                <span className="h-2 w-2 shrink-0 rounded-full bg-brand" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm text-slate-300">{d.title}</p>
                  <p className="text-xs text-slate-500">{d.category} · {d.entity_count} entities · {d.chunk_count} chunks</p>
                </div>
                <span className="text-xs font-mono text-slate-500">{d.score.toFixed(1)}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <BarChart3 className="h-4 w-4 text-accent-cyan" /> Top entities
            </h2>
            <Badge tone="cyan">knowledge graph</Badge>
          </div>
          <div className="space-y-2">
            {(data?.top_entities ?? []).slice(0, 10).map((e, i) => (
              <div key={e.id} className="flex items-center gap-3 rounded-lg bg-base-800/40 px-3.5 py-2.5">
                <span className="w-4 text-right text-xs text-slate-600">{i + 1}</span>
                <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: ENTITY_COLORS[e.type] ?? "#94a3b8" }} />
                <p className="min-w-0 flex-1 truncate text-sm text-slate-300">{e.name}</p>
                <span className="text-xs text-slate-500">degree {e.degree}</span>
                <span className="text-xs text-slate-500">{e.source_count} docs</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h2 className="mb-4 text-sm font-semibold text-slate-200">Recent activity</h2>
        <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
          {(data?.activity ?? []).slice(0, 12).map((a, i) => (
            <div key={i} className="flex items-center gap-3 rounded-lg bg-base-800/40 px-3.5 py-2.5">
              <span className={`h-2 w-2 shrink-0 rounded-full ${a.type === "job" ? "bg-cyan-400" : "bg-brand"}`} />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm text-slate-300">{a.action}</p>
                <p className="text-xs text-slate-500">{a.user || a.resource} · {timeAgo(a.created_at)}</p>
              </div>
            </div>
          ))}
          {!data?.activity?.length && <p className="text-sm text-slate-500">No activity recorded.</p>}
        </div>
      </div>
    </div>
  );
}

function ChartCard({ title, subtitle, children }: { title: string; subtitle?: string; children: React.ReactNode }) {
  return (
    <div className="card p-5">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-200">{title}</h2>
        {subtitle && <Badge tone="slate">{subtitle}</Badge>}
      </div>
      <div className="h-56">{children}</div>
    </div>
  );
}
