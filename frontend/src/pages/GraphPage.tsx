import {
  ArrowRight, Filter, GitBranch, Layers, Network, Route, Search, Users2,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { KnowledgeGraph } from "@/components/graph/KnowledgeGraph";
import { useCentrality, useCommunities, useEntities, useGraph, usePath } from "@/lib/queries";
import { Badge, PageLoader } from "@/components/ui";
import { ENTITY_COLORS, titleCase } from "@/lib/utils";
import type { GraphNode } from "@/lib/types";

export function GraphPage() {
  const [params] = useSearchParams();
  const initialEntity = params.get("entity") ? Number(params.get("entity")) : undefined;
  const [typeFilter, setTypeFilter] = useState("");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [source, setSource] = useState<number>(initialEntity ?? 0);
  const [target, setTarget] = useState(0);
  const [highlight, setHighlight] = useState<Set<string>>();

  const { data, isLoading } = useGraph({ type: typeFilter, search: debouncedSearch, limit: 500 });
  const { data: entities } = useEntities("", "", );
  const centrality = useCentrality("pagerank");
  const communities = useCommunities();
  const path = usePath(source, target);

  const nodeById = useMemo(() => {
    const m = new Map<number, GraphNode>();
    (entities ?? []).forEach((e) => m.set(e.id, { id: String(e.id), label: e.name, type: e.type, color: ENTITY_COLORS[e.type] ?? "#94a3b8", size: 20, source_count: e.source_count, confidence: e.confidence, degree: e.degree, is_core: e.is_core }));
    return m;
  }, [entities]);

  if (isLoading) return <PageLoader />;

  const typeOptions = Object.entries(data?.stats.entity_types ?? {}).sort((a, b) => b[1] - a[1]);

  return (
    <div className="flex h-[calc(100vh-7rem)] flex-col gap-4 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Knowledge Graph</h1>
          <p className="mt-1 text-sm text-slate-500">
            {data?.stats.nodes ?? 0} entities · {data?.stats.edges ?? 0} relationships — zoom, pan, and explore.
          </p>
        </div>
      </div>

      {/* Controls */}
      <div className="card flex flex-wrap items-center gap-3 p-3.5">
        <div className="relative min-w-52 flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            className="input !py-2 !pl-10"
            placeholder="Filter graph by entity name…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setTimeout(() => setDebouncedSearch(e.target.value), 400);
            }}
          />
        </div>
        <select className="input !w-44 !py-2" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All entity types</option>
          {typeOptions.map(([t, c]) => (
            <option key={t} value={t}>{titleCase(t)} ({c})</option>
          ))}
        </select>

        {/* Path discovery */}
        <div className="flex items-center gap-2 rounded-lg border border-base-700 bg-base-800/60 px-3 py-1.5">
          <GitBranch className="h-4 w-4 text-accent-cyan" />
          <select
            className="bg-transparent text-sm text-slate-300 outline-none"
            value={source}
            onChange={(e) => setSource(Number(e.target.value))}
          >
            <option value={0}>Source…</option>
            {Array.from(nodeById.entries()).slice(0, 80).map(([id, n]) => (
              <option key={id} value={id}>{n.label}</option>
            ))}
          </select>
          <ArrowRight className="h-3.5 w-3.5 text-slate-500" />
          <select
            className="bg-transparent text-sm text-slate-300 outline-none"
            value={target}
            onChange={(e) => setTarget(Number(e.target.value))}
          >
            <option value={0}>Target…</option>
            {Array.from(nodeById.entries()).slice(0, 80).map(([id, n]) => (
              <option key={id} value={id}>{n.label}</option>
            ))}
          </select>
          {path.data?.found && (
            <Badge tone="emerald">{path.data.length} hops</Badge>
          )}
        </div>
      </div>

      <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-4">
        {/* Graph canvas */}
        <div className="card relative min-h-[420px] overflow-hidden lg:col-span-3">
          <KnowledgeGraph
            data={data}
            highlighted={highlight}
            onNodeClick={(n) => setSelected(n)}
          />
          {selected && (
            <div className="absolute left-4 top-4 z-10 max-w-xs rounded-xl border border-base-600 bg-base-850/95 p-4 shadow-glow-sm backdrop-blur">
              <div className="mb-2 flex items-center justify-between">
                <Badge tone="brand">{titleCase(selected.type)}</Badge>
                <button className="text-xs text-slate-500 hover:text-slate-300" onClick={() => setSelected(null)}>✕</button>
              </div>
              <p className="text-base font-bold text-slate-100">{selected.label}</p>
              <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-base-800 px-2.5 py-1.5">
                  <p className="text-slate-500">Degree</p>
                  <p className="font-semibold text-slate-200">{selected.degree}</p>
                </div>
                <div className="rounded-lg bg-base-800 px-2.5 py-1.5">
                  <p className="text-slate-500">Confidence</p>
                  <p className="font-semibold text-slate-200">{Math.round(selected.confidence * 100)}%</p>
                </div>
              </div>
              <button
                className="btn-secondary mt-3 w-full !py-1.5 text-xs"
                onClick={() => {
                  setHighlight(new Set([selected.id]));
                  setSelected(null);
                }}
              >
                <Filter className="h-3.5 w-3.5" /> Focus neighborhood
              </button>
            </div>
          )}
        </div>

        {/* Right rail */}
        <div className="flex min-h-0 flex-col gap-4 overflow-y-auto">
          {/* Centrality */}
          <div className="card p-4">
            <h3 className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-400">
              <Users2 className="h-3.5 w-3.5 text-accent-pink" /> Central entities (PageRank)
            </h3>
            <div className="space-y-1.5">
              {(centrality.data ?? []).slice(0, 8).map((c, i) => (
                <div key={c.entity_id} className="flex items-center gap-2 text-sm">
                  <span className="w-4 text-right text-xs text-slate-600">{i + 1}</span>
                  <span
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ background: ENTITY_COLORS[c.type] ?? "#94a3b8" }}
                  />
                  <button
                    className="truncate text-slate-300 hover:text-brand-light"
                    onClick={() => {
                      const n = nodeById.get(c.entity_id);
                      if (n) setSelected(n);
                    }}
                  >
                    {c.name}
                  </button>
                  <span className="ml-auto text-xs text-slate-500">{c.score.toFixed(3)}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Communities */}
          <div className="card p-4">
            <h3 className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-400">
              <Layers className="h-3.5 w-3.5 text-accent-cyan" /> Communities
            </h3>
            <div className="space-y-2">
              {(communities.data ?? []).slice(0, 6).map((c: any) => (
                <div key={c.id} className="rounded-lg bg-base-800/50 p-2.5">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-medium text-slate-300">{c.top_entity || c.name}</p>
                    <Badge tone="cyan">{c.size}</Badge>
                  </div>
                  <p className="mt-0.5 text-[11px] text-slate-500">density {c.density}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
