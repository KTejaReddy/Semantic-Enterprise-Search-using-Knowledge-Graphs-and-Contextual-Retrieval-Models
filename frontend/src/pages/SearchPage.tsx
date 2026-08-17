import { motion } from "framer-motion";
import {
  BookOpen, Filter, GitBranch, Info, Link2, Search, Sparkles, Zap,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useSearch } from "@/lib/queries";
import { Badge, EmptyState, PageLoader } from "@/components/ui";
import { ENTITY_COLORS, formatDate, titleCase } from "@/lib/utils";

export function SearchPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const initialQ = params.get("q") ?? "";
  const [query, setQuery] = useState(initialQ);
  const [submitted, setSubmitted] = useState(initialQ);
  const [mode, setMode] = useState("hybrid");
  const [expand, setExpand] = useState(true);
  const { data, isLoading, isFetching } = useSearch(
    submitted.trim() ? { query: submitted, mode, limit: 10, expand_context: expand, explain: true } : null
  );

  useEffect(() => {
    const q = params.get("q");
    if (q) {
      setQuery(q);
      setSubmitted(q);
    }
  }, [params]);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) setSubmitted(query.trim());
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="mx-auto max-w-3xl text-center">
        <h1 className="text-3xl font-bold text-slate-100">Semantic Enterprise Search</h1>
        <p className="mt-2 text-sm text-slate-500">
          Hybrid retrieval — keyword · dense vectors · knowledge-graph reasoning
        </p>

        <form onSubmit={submit} className="relative mt-6">
          <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-500" />
          <input
            autoFocus
            className="input !rounded-2xl !py-4 !pl-12 !pr-28 !text-base shadow-glow-sm"
            placeholder="Ask anything… e.g. “who works on Project Atlas?”"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button
            type="submit"
            disabled={isFetching}
            className="btn-primary absolute right-2 top-1/2 -translate-y-1/2 !py-2"
          >
            <Search className="h-4 w-4" /> Search
          </button>
        </form>

        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          {(["hybrid", "semantic", "keyword", "graph"] as const).map((m) => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={`chip transition-all ${
                mode === m
                  ? "border-brand bg-brand/15 text-brand-light shadow-glow-sm"
                  : "border-base-600 text-slate-400 hover:border-base-500 hover:text-slate-200"
              }`}
            >
              {m === "hybrid" && <Zap className="h-3 w-3" />}
              {m === "semantic" && <Sparkles className="h-3 w-3" />}
              {m === "keyword" && <BookOpen className="h-3 w-3" />}
              {m === "graph" && <GitBranch className="h-3 w-3" />}
              {titleCase(m)}
            </button>
          ))}
          <label className="chip cursor-pointer border-base-600 text-slate-400 hover:text-slate-200">
            <input type="checkbox" className="mr-1" checked={expand} onChange={(e) => setExpand(e.target.checked)} />
            Context expansion
          </label>
        </div>
      </div>

      {isLoading && submitted ? (
        <PageLoader />
      ) : submitted ? (
        <div className="mx-auto max-w-5xl">
          <div className="mb-4 flex items-center justify-between">
            <p className="text-sm text-slate-400">
              <span className="font-semibold text-slate-200">{data?.total ?? 0}</span> results for “
              <span className="text-brand-light">{submitted}</span>”
              {data && <span className="ml-2 text-slate-500">· {data.latency_ms}ms · {titleCase(mode)}</span>}
            </p>
            {data?.expanded_query && (
              <p className="hidden max-w-xs truncate text-xs text-slate-600 lg:block" title={data.expanded_query}>
                Expanded: {data.expanded_query}
              </p>
            )}
          </div>

          {data?.explanation && (
            <div className="mb-4 flex items-start gap-2 rounded-lg border border-cyan-500/20 bg-cyan-500/5 px-4 py-3 text-xs text-cyan-300/80">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              {data.explanation}
            </div>
          )}            {data?.suggested_entities?.length ? (
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Matched entities:</span>
              {data.suggested_entities.map((e: any) => (
                <span key={e.id} className="chip border-base-600 text-slate-300">
                  <span className="h-2 w-2 rounded-full" style={{ background: ENTITY_COLORS[e.type] ?? "#94a3b8" }} />
                  {e.name}
                </span>
              ))}
            </div>
          ) : null}

          <div className="space-y-4">
            {(data?.results ?? []).map((r: any, i: number) => (
              <motion.div
                key={r.document_id}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.04 }}
                className="card group p-5 transition-all hover:border-brand/40 hover:shadow-glow-sm"
              >
                <div className="flex items-start justify-between gap-4">
                  <button
                    className="text-left"
                    onClick={() => navigate(`/documents/${r.document_id}`)}
                  >
                    <h3 className="text-base font-semibold text-slate-100 group-hover:text-brand-light">
                      {r.title}
                    </h3>
                  </button>
                  <div className="flex shrink-0 items-center gap-2">
                    <Badge tone={r.confidence > 0.7 ? "emerald" : r.confidence > 0.4 ? "amber" : "slate"}>
                      {Math.round(r.confidence * 100)}% conf
                    </Badge>
                    <span className="text-xs font-semibold text-slate-500">{r.score.toFixed(3)}</span>
                  </div>
                </div>

                <p className="mt-2 text-sm leading-relaxed text-slate-400">{r.snippet}</p>

                <div className="mt-3 flex flex-wrap items-center gap-2">
                  {r.matched_by.map((m: string) => (
                    <span key={m} className="badge border border-brand/30 bg-brand/10 text-brand-light">
                      {m}
                    </span>
                  ))}
                  <span className="text-xs text-slate-600">{titleCase(r.doc_type)} · {titleCase(r.category)} · {formatDate(r.created_at)}</span>
                  {r.related_entities?.slice(0, 4).map((e: any) => (
                    <span key={e.id} className="chip border-base-700 text-xs text-slate-400">
                      <Link2 className="h-3 w-3" /> {e.name}
                    </span>
                  ))}
                </div>

                {r.related_documents?.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2 border-t border-base-700/40 pt-3">
                    <span className="text-xs text-slate-600">Related:</span>
                    {r.related_documents.slice(0, 3).map((rd: any) => (
                      <button
                        key={rd.document_id}
                        className="text-xs text-brand-light hover:underline"
                        onClick={() => navigate(`/documents/${rd.document_id}`)}
                      >
                        {rd.title}
                      </button>
                    ))}
                  </div>
                )}
              </motion.div>
            ))}
            {data && data.results.length === 0 && (
              <div className="card">
                <EmptyState
                  icon={<Search className="h-10 w-10" />}
                  title="No results found"
                  subtitle="Try a different query, another retrieval mode, or ingest more documents."
                />
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="mx-auto max-w-2xl">
          <EmptyState
            icon={<Search className="h-10 w-10" />}
            title="Search across your enterprise knowledge"
            subtitle="Try queries like “who works on Project Atlas”, “cybersecurity policies”, or “what changed in the HR policy”."
          />
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {[
              { q: "Who leads the Cybersecurity department?", icon: <Filter className="h-4 w-4" /> },
              { q: "What projects involve AI?", icon: <Sparkles className="h-4 w-4" /> },
              { q: "GDPR data privacy guidelines", icon: <BookOpen className="h-4 w-4" /> },
            ].map((s) => (
              <button
                key={s.q}
                onClick={() => { setQuery(s.q); setSubmitted(s.q); }}
                className="card p-4 text-left text-sm text-slate-400 transition-all hover:border-brand/40 hover:text-slate-200"
              >
                <span className="mb-2 block text-brand-light">{s.icon}</span>
                “{s.q}”
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
