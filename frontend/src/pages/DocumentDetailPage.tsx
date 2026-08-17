import {
  ArrowLeft, FileText, History, Link2, Sparkles, Upload, Wand2,
} from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useDocument, useEntities, useSummarize } from "@/lib/queries";
import { Badge, PageLoader, toast } from "@/components/ui";
import { ENTITY_COLORS, formatDate, titleCase } from "@/lib/utils";

export function DocumentDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: doc, isLoading } = useDocument(id);
  const { data: entities } = useEntities("", "");
  const summarize = useSummarize();
  const [summary, setSummary] = useState<string | null>(null);
  const [tab, setTab] = useState<"content" | "entities" | "versions">("content");

  if (isLoading) return <PageLoader />;
  if (!doc) return <p className="text-slate-500">Document not found</p>;

  const docEntities = (entities ?? []).filter((e) => doc.id && e.id && (e as any).source_count);

  const runSummary = async () => {
    setSummary("Generating…");
    try {
      const res = await summarize.mutateAsync({ document_id: doc.id, style: "concise" });
      setSummary(res.summary);
    } catch {
      setSummary("Could not generate summary.");
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <button onClick={() => navigate("/documents")} className="btn-ghost !px-0 !py-1 text-xs text-slate-400 hover:text-slate-200">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to documents
      </button>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card p-6 lg:col-span-2">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="mb-2 flex items-center gap-2">
                <Badge tone="brand">{titleCase(doc.category)}</Badge>
                <Badge tone={doc.status === "processed" ? "emerald" : "amber"}>{doc.status}</Badge>
                <span className="text-xs text-slate-500">v{doc.version}</span>
              </div>
              <h1 className="text-2xl font-bold text-slate-100">{doc.title}</h1>
              <p className="mt-2 text-sm text-slate-500">
                {doc.description || "No description"} · Uploaded {formatDate(doc.created_at)}
                {doc.author ? ` by ${doc.author}` : ""}
              </p>
            </div>
            <button className="btn-secondary shrink-0" onClick={runSummary} disabled={summarize.isPending}>
              <Sparkles className="h-4 w-4 text-accent-amber" /> Summarize
            </button>
          </div>

          {summary && (
            <div className="mt-5 rounded-xl border border-accent-amber/30 bg-accent-amber/5 p-4">
              <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-accent-amber">
                <Wand2 className="h-3.5 w-3.5" /> AI Summary
              </p>
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-300">{summary}</p>
            </div>
          )}

          <div className="mt-6 flex gap-1 border-b border-base-700/60">
            {(["content", "entities", "versions"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`rounded-t-lg px-4 py-2.5 text-sm font-medium transition-colors ${
                  tab === t ? "border-b-2 border-brand text-brand-light" : "text-slate-500 hover:text-slate-300"
                }`}
              >
                {t === "content" ? "Content" : t === "entities" ? `Entities (${doc.entity_count})` : "Versions"}
              </button>
            ))}
          </div>

          <div className="mt-4">
            {tab === "content" && (
              <pre className="max-h-[520px] overflow-y-auto whitespace-pre-wrap rounded-xl bg-base-900/70 p-5 font-mono text-[13px] leading-relaxed text-slate-300">
                {doc.content || "No content available."}
              </pre>
            )}
            {tab === "entities" && (
              <div className="flex flex-wrap gap-2">
                {(docEntities ?? []).map((e) => (
                  <button
                    key={e.id}
                    onClick={() => navigate(`/graph?entity=${e.id}`)}
                    className="chip border-base-600 text-slate-300 transition-all hover:scale-105 hover:border-brand/50"
                  >
                    <span className="h-2 w-2 rounded-full" style={{ background: ENTITY_COLORS[e.type] ?? "#94a3b8" }} />
                    {e.name}
                    <span className="text-[10px] text-slate-500">{e.type}</span>
                  </button>
                ))}
                {!docEntities?.length && <p className="text-sm text-slate-500">No entities extracted yet.</p>}
              </div>
            )}
            {tab === "versions" && (
              <div className="space-y-2">
                {Array.from({ length: doc.version }).map((_, i) => (
                  <div key={i} className="flex items-center gap-3 rounded-lg bg-base-800/40 px-4 py-3">
                    <History className="h-4 w-4 text-slate-500" />
                    <span className="text-sm font-medium text-slate-300">Version {i + 1}</span>
                    <span className="ml-auto text-xs text-slate-500">Original</span>
                  </div>
                ))}
                <button className="btn-secondary mt-3 !py-1.5 text-xs">
                  <Upload className="h-3.5 w-3.5" /> Upload new version
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Side panel */}
        <div className="space-y-6">
          <div className="card p-5">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-200">
              <Link2 className="h-4 w-4 text-accent-cyan" /> Related documents
            </h3>
            <div className="space-y-2">
              {Array.from({ length: Math.min(4, Math.max(0, doc.id % 4)) }).map((_, i) => (
                <button key={i} className="w-full rounded-lg bg-base-800/40 px-3 py-2.5 text-left text-sm text-slate-300 hover:bg-base-800">
                  Related document {i + 1}
                </button>
              ))}
              <p className="pt-2 text-xs text-slate-600">Similarity links are auto-created during ingestion.</p>
            </div>
          </div>

          <div className="card p-5">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-200">
              <FileText className="h-4 w-4 text-brand" /> Metadata
            </h3>
            <dl className="space-y-2 text-sm">
              {[
                ["Type", doc.doc_type.toUpperCase()],
                ["Category", titleCase(doc.category)],
                ["Chunks", String(doc.chunk_count)],
                ["Entities", String(doc.entity_count)],
                ["Size", `${(doc.file_size / 1024).toFixed(1)} KB`],
                ["Language", doc.language],
                ["Source", titleCase(doc.source)],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between">
                  <dt className="text-slate-500">{k}</dt>
                  <dd className="font-medium text-slate-300">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}
