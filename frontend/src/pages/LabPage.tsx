import {
  Beaker, FlaskConical, GitBranch, Play, Workflow,
} from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { useEntities } from "@/lib/queries";
import { Badge, PageLoader, toast } from "@/components/ui";
import { ENTITY_COLORS, titleCase } from "@/lib/utils";

export function LabPage() {
  const [tab, setTab] = useState<"experiments" | "training" | "workflows">("experiments");
  const [experiment, setExperiment] = useState<any>(null);
  const [running, setRunning] = useState(false);
  const { data: entities } = useEntities("", "", );
  const [trainDoc, setTrainDoc] = useState("");
  const [trainMethod, setTrainMethod] = useState("rules");
  const [trainResult, setTrainResult] = useState<any>(null);

  const runExperiment = async (type: string, extra: Record<string, any> = {}) => {
    setRunning(true);
    setExperiment(null);
    try {
      const { data } = await api.post("/lab/experiments", { type, ...extra });
      setExperiment(data);
    } catch (e: any) {
      toast("error", e?.response?.data?.detail || "Experiment failed");
    } finally {
      setRunning(false);
    }
  };

  const train = async () => {
    if (!trainDoc) return toast("error", "Select a document");
    setTrainResult(null);
    try {
      const { data } = await api.post("/lab/train", { document_id: Number(trainDoc), method: trainMethod });
      setTrainResult(data);
      toast("success", "Document retrained");
    } catch (e: any) {
      toast("error", e?.response?.data?.detail || "Training failed");
    }
  };

  const topEntities = (entities ?? []).slice(0, 30);

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Knowledge Graph Lab</h1>
        <p className="mt-1 text-sm text-slate-500">
          Run graph experiments, train extraction models, and inspect the retrieval pipeline.
        </p>
      </div>

      <div className="flex gap-1 rounded-xl bg-base-800/60 p-1">
        {(["experiments", "training", "workflows"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`flex-1 rounded-lg px-4 py-2 text-sm font-medium transition-all ${
              tab === t ? "bg-brand text-white shadow-glow-sm" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            {titleCase(t)}
          </button>
        ))}
      </div>

      {tab === "experiments" && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4">
            {[
              { type: "centrality", label: "PageRank centrality", desc: "Find the most influential entities in the graph.", icon: <GitBranch className="h-4 w-4" /> },
              { type: "communities", label: "Community detection", desc: "Discover clusters using Louvain modularity.", icon: <Workflow className="h-4 w-4" /> },
            ].map((e) => (
              <button
                key={e.type}
                onClick={() => runExperiment(e.type)}
                disabled={running}
                className="card w-full p-5 text-left transition-all hover:border-brand/40"
              >
                <div className="mb-2 flex items-center justify-between">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand/10 text-brand-light">{e.icon}</span>
                  {running && <span className="text-xs text-slate-500">running…</span>}
                </div>
                <p className="font-semibold text-slate-200">{e.label}</p>
                <p className="mt-1 text-xs text-slate-500">{e.desc}</p>
              </button>
            ))}

            <div className="card p-5">
              <p className="mb-3 text-sm font-semibold text-slate-200">Shortest path probe</p>
              <div className="flex items-center gap-2">
                <select className="input flex-1 !py-2" defaultValue="">
                  <option value="" disabled>Source…</option>
                  {topEntities.map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}
                </select>
                <select className="input flex-1 !py-2" defaultValue="">
                  <option value="" disabled>Target…</option>
                  {topEntities.map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}
                </select>
                <button className="btn-primary !px-3 !py-2" onClick={() => {
                  const s = document.querySelectorAll("select")[0] as HTMLSelectElement;
                  const t = document.querySelectorAll("select")[1] as HTMLSelectElement;
                  if (s.value && t.value) runExperiment("path_probe", { source: Number(s.value), target: Number(t.value) });
                }} disabled={running}>
                  <Play className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>

          <div className="card p-5 lg:col-span-2">
            <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
              <Beaker className="h-4 w-4 text-accent-cyan" /> Experiment output
            </h3>
            {!experiment && !running && (
              <p className="py-16 text-center text-sm text-slate-500">Run an experiment to see results here.</p>
            )}
            {running && <PageLoader />}
            {experiment && (
              <div className="space-y-3">
                <Badge tone="brand">{experiment.experiment}</Badge>
                <pre className="max-h-[460px] overflow-auto rounded-xl bg-base-900/70 p-4 font-mono text-xs leading-relaxed text-slate-300">
                  {JSON.stringify(experiment, null, 2)}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "training" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="card p-5">
            <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
              <FlaskConical className="h-4 w-4 text-accent-amber" /> Trainer Mode
            </h3>
            <p className="mb-4 text-xs text-slate-500">
              Re-run entity & relationship extraction on a document with a different backend, then inspect the outcome.
            </p>
            <div className="space-y-3">
              <div>
                <label className="label">Document</label>
                <input
                  className="input font-mono !text-xs"
                  placeholder="Document ID (e.g. 1)"
                  value={trainDoc}
                  onChange={(e) => setTrainDoc(e.target.value)}
                />
              </div>
              <div>
                <label className="label">Extraction method</label>
                <select className="input" value={trainMethod} onChange={(e) => setTrainMethod(e.target.value)}>
                  <option value="rules">Rules (offline NLP)</option>
                  <option value="spacy">spaCy NER</option>
                  <option value="llm">LLM extraction (BYOK)</option>
                </select>
              </div>
              <button className="btn-primary" onClick={train} disabled={running}>
                <Play className="h-4 w-4" /> Train document
              </button>
            </div>
            {trainResult && (
              <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4">
                <p className="text-sm font-medium text-emerald-400">Training complete</p>
                <p className="mt-1 text-xs text-slate-400">
                  {trainResult.title} — {trainResult.entities} entities · {trainResult.chunks} chunks · {trainResult.status}
                </p>
              </div>
            )}
          </div>
          <div className="card p-5">
            <h3 className="mb-4 text-sm font-semibold text-slate-200">How extraction works</h3>
            <div className="space-y-3 text-sm text-slate-400">
              {[
                ["1", "Text normalization", "PDFs, DOCX and spreadsheets are converted to clean text with structure hints preserved."],
                ["2", "Entity detection", "Heuristics + lexicons recognize people, departments, projects, technologies, policies and locations."],
                ["3", "Relationship extraction", "Verb frames (“X leads Y”), possessive patterns and co-occurrence build typed edges."],
                ["4", "Graph upsert", "Entities & relationships merge into the knowledge graph with confidence scores and evidence."],
                ["5", "Embedding & indexing", "Chunks are embedded and pushed to the vector store for semantic retrieval."],
              ].map(([n, title, desc]) => (
                <div key={n} className="flex gap-3 rounded-lg bg-base-800/40 p-3">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand/15 text-xs font-bold text-brand-light">{n}</span>
                  <div>
                    <p className="font-medium text-slate-300">{title}</p>
                    <p className="mt-0.5 text-xs text-slate-500">{desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "workflows" && (
        <div className="grid gap-4 md:grid-cols-2">
          {[
            { name: "auto_ingest", desc: "Extract, chunk, embed and graph a document", steps: ["extract_text", "process"] },
            { name: "llm_ingest", desc: "Process a document using LLM extraction", steps: ["process (llm)"] },
          ].map((w) => (
            <div key={w.name} className="card p-5">
              <div className="mb-3 flex items-center justify-between">
                <p className="flex items-center gap-2 font-semibold text-slate-200">
                  <Workflow className="h-4 w-4 text-accent-cyan" /> {w.name}
                </p>
                <Badge tone="emerald">ready</Badge>
              </div>
              <p className="text-xs text-slate-500">{w.desc}</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {w.steps.map((s, i) => (
                  <span key={i} className="chip border-base-600 text-xs text-slate-400">
                    {s}
                    {i < w.steps.length - 1 && " →"}
                  </span>
                ))}
              </div>
            </div>
          ))}
          <div className="card border-dashed p-5 text-sm text-slate-500 lg:col-span-2">
            <p className="flex items-center gap-2">
              <GitBranch className="h-4 w-4 text-slate-600" />
              The workflow engine chains service steps with an event-driven rule system — extendable via the module registry.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
