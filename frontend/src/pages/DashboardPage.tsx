import { motion } from "framer-motion";
import {
  Activity, ArrowUpRight, FileText, Layers, Network, Search, Sparkles, Users, Zap,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import {
  Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { useDashboard, useRecommendations } from "@/lib/queries";
import { useRecentDocuments } from "@/lib/hooks";
import { Badge, PageLoader, StatCard, toast } from "@/components/ui";
import { useAuthStore } from "@/store/auth";
import { ENTITY_COLORS, timeAgo } from "@/lib/utils";

export function DashboardPage() {
  const { data, isLoading } = useDashboard();
  const { data: recommendations } = useRecommendations();
  const { data: recentDocs } = useRecentDocuments();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);

  if (isLoading) return <PageLoader />;
  const s = data?.summary;

  const categoryData = data?.charts.documents_by_category as { name: string; value: number }[] | undefined;
  const docByDay = data?.charts.documents_by_day as { date: string; count: number }[] | undefined;
  const entityTypeData = data?.charts.entity_types as { name: string; value: number }[] | undefined;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">
            Welcome back, {user?.full_name.split(" ")[0] ?? "there"}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Here's what's happening across your enterprise knowledge base.
          </p>
        </div>
        <Link to="/search" className="btn-primary">
          <Search className="h-4 w-4" /> Search knowledge
        </Link>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <StatCard label="Documents" value={s?.documents ?? 0} icon={<FileText className="h-5 w-5" />} delay={0} sub={`${s?.documents_processed ?? 0} processed`} />
        <StatCard label="Entities" value={s?.entities ?? 0} icon={<Layers className="h-5 w-5 text-accent-pink" />} accent="text-accent-pink" delay={0.05} />
        <StatCard label="Relationships" value={s?.relationships ?? 0} icon={<Network className="h-5 w-5 text-accent-cyan" />} accent="text-accent-cyan" delay={0.1} />
        <StatCard label="Searches" value={s?.searches ?? 0} icon={<Search className="h-5 w-5 text-accent-emerald" />} accent="text-accent-emerald" delay={0.15} sub="last 30 days" />
        <StatCard label="Users" value={s?.users ?? 0} icon={<Users className="h-5 w-5 text-accent-amber" />} accent="text-accent-amber" delay={0.2} />
        <StatCard label="Tokens used" value={(s?.tokens_used ?? 0).toLocaleString()} icon={<Zap className="h-5 w-5 text-accent-red" />} accent="text-accent-red" delay={0.25} sub="AI inference" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Ingestion trend */}
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="card p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-200">Knowledge ingestion</h2>
            <Badge tone="cyan">last 30 days</Badge>
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={docByDay ?? []}>
                <defs>
                  <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#6366f1" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1a2342" />
                <XAxis dataKey="date" stroke="#475569" fontSize={10} tickFormatter={(v) => v.slice(5)} />
                <YAxis stroke="#475569" fontSize={10} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ background: "#0e1428", border: "1px solid #1e2a4d", borderRadius: 8, fontSize: 12 }}
                />
                <Area type="monotone" dataKey="count" stroke="#6366f1" strokeWidth={2} fill="url(#grad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Entity distribution */}
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }} className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-200">Entity types</h2>
            <Badge tone="brand">knowledge graph</Badge>
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={entityTypeData ?? []}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={45}
                  outerRadius={80}
                  paddingAngle={3}
                >
                  {(entityTypeData ?? []).map((e) => (
                    <Cell key={e.name} fill={ENTITY_COLORS[e.name] ?? "#6366f1"} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#0e1428", border: "1px solid #1e2a4d", borderRadius: 8, fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {(entityTypeData ?? []).slice(0, 8).map((e) => (
              <span key={e.name} className="chip border-base-600 text-slate-400">
                <span className="h-2 w-2 rounded-full" style={{ background: ENTITY_COLORS[e.name] ?? "#6366f1" }} />
                {e.name} · {e.value}
              </span>
            ))}
          </div>
        </motion.div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Recent documents */}
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="card p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-200">Recent documents</h2>
            <Link to="/documents" className="flex items-center gap-1 text-xs text-brand-light hover:underline">
              View all <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="space-y-2">
            {(recentDocs ?? []).slice(0, 6).map((doc) => (
              <button
                key={doc.id}
                onClick={() => navigate(`/documents/${doc.id}`)}
                className="group flex w-full items-center gap-4 rounded-lg border border-base-700/50 bg-base-800/40 px-4 py-3 text-left transition-all hover:border-brand/40 hover:bg-base-800"
              >
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand-light">
                  <FileText className="h-4 w-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-slate-200 group-hover:text-white">{doc.title}</p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {doc.category} · {doc.doc_type.toUpperCase()} · {timeAgo(doc.created_at)}
                  </p>
                </div>
                <Badge tone={doc.status === "processed" ? "emerald" : doc.status === "processing" ? "cyan" : "amber"}>
                  {doc.status}
                </Badge>
              </button>
            ))}
            {!recentDocs?.length && (
              <p className="py-8 text-center text-sm text-slate-500">No documents yet — upload your first one.</p>
            )}
          </div>
        </motion.div>

        {/* Recommendations */}
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 }} className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <Sparkles className="h-4 w-4 text-accent-amber" /> Recommended for you
            </h2>
          </div>
          <div className="space-y-2.5">
            {(recommendations ?? []).slice(0, 5).map((rec: any) => (
              <button
                key={rec.id}
                onClick={() => rec.document_id && navigate(`/documents/${rec.document_id}`)}
                className="w-full rounded-lg border border-base-700/50 bg-base-800/40 p-3 text-left transition-all hover:border-brand/40"
              >
                <p className="truncate text-sm font-medium text-slate-200">{rec.title || "Recommendation"}</p>
                <p className="mt-1 text-xs text-slate-500">{rec.reason}</p>
              </button>
            ))}
            {!recommendations?.length && (
              <div className="rounded-lg border border-dashed border-base-700 p-5 text-center">
                <p className="text-sm text-slate-500">Run a few searches and we'll learn what matters to you.</p>
                <button
                  className="btn-secondary mt-3 !py-1.5 text-xs"
                  onClick={() => navigate("/search")}
                >
                  Start searching
                </button>
              </div>
            )}
          </div>
        </motion.div>
      </div>

      {/* Activity stream */}
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="card p-5">
        <div className="mb-4 flex items-center gap-2">
          <Activity className="h-4 w-4 text-accent-cyan" />
          <h2 className="text-sm font-semibold text-slate-200">Platform activity</h2>
        </div>
        <div className="grid gap-2 md:grid-cols-2">
          {(data?.activity ?? []).slice(0, 8).map((a: any, i: number) => (
            <div key={i} className="flex items-center gap-3 rounded-lg bg-base-800/40 px-3 py-2.5">
              <span className="h-2 w-2 shrink-0 rounded-full bg-brand" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm text-slate-300">{a.action}</p>
                <p className="text-xs text-slate-500">
                  {a.user || a.resource} · {timeAgo(a.created_at)}
                </p>
              </div>
            </div>
          ))}
          {!data?.activity?.length && (
            <p className="text-sm text-slate-500">No recent activity.</p>
          )}
        </div>
      </motion.div>
    </div>
  );
}
