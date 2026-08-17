import { Activity, Cpu, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useInferenceLogs } from "@/lib/queries";
import { Badge, PageLoader, toast } from "@/components/ui";
import { timeAgo, titleCase } from "@/lib/utils";

const EMBEDDING_MODELS = [
  { id: 1, name: "Local MiniLM (hashing fallback)", model_key: "local", kind: "local", dimension: 384, is_active: true },
  { id: 2, name: "BGE Base (sentence-transformers)", model_key: "BAAI/bge-base-en-v1.5", kind: "local", dimension: 768, is_active: false },
  { id: 3, name: "E5 Small (sentence-transformers)", model_key: "intfloat/e5-small-v2", kind: "local", dimension: 384, is_active: false },
  { id: 4, name: "OpenAI text-embedding-3-small", model_key: "text-embedding-3-small", kind: "provider", dimension: 1536, is_active: false },
];

export function ModelManagerPage() {
  const { data: logsData, isLoading } = useInferenceLogs();
  const [models, setModels] = useState(EMBEDDING_MODELS);
  const [addOpen, setAddOpen] = useState(false);
  const [form, setForm] = useState({ name: "", model_key: "", kind: "local", dimension: 384 });

  if (isLoading) return <PageLoader />;
  const logs = logsData?.logs ?? [];
  const stats = logsData?.stats ?? {};

  const toggle = (id: number) => {
    setModels((m) => m.map((x) => (x.id === id ? { ...x, is_active: !x.is_active } : x)));
    toast("info", "Model preference saved");
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Model Manager</h1>
          <p className="mt-1 text-sm text-slate-500">Embedding models, provider routing and inference telemetry.</p>
        </div>
        <button className="btn-primary" onClick={() => setAddOpen(true)}>
          <Plus className="h-4 w-4" /> Add model
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="card p-4">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Total inference calls</p>
          <p className="mt-1 text-xl font-bold text-slate-100">{logs.length}</p>
        </div>
        <div className="card p-4">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Tokens consumed</p>
          <p className="mt-1 text-xl font-bold text-slate-100">{(stats.total_tokens ?? 0).toLocaleString()}</p>
        </div>
        <div className="card p-4">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Success rate</p>
          <p className="mt-1 text-xl font-bold text-emerald-400">
            {(() => {
              const ok = stats.by_status?.success ?? 0;
              const total = Object.values(stats.by_status ?? {}).reduce((a: number, b: any) => a + b, 0) || 1;
              return Math.round((ok / total) * 100);
            })()}%
          </p>
        </div>
        <div className="card p-4">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Embedding dim</p>
          <p className="mt-1 text-xl font-bold text-cyan-400">{models.find((m) => m.is_active)?.dimension ?? 384}</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Embedding models */}
        <div className="card p-5">
          <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Cpu className="h-4 w-4 text-brand" /> Embedding models
          </h2>
          <div className="space-y-2.5">
            {models.map((m) => (
              <div key={m.id} className="flex items-center gap-3 rounded-xl border border-base-700/50 bg-base-800/40 p-4 transition-all hover:border-brand/30">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-slate-200">{m.name}</p>
                  <p className="mt-0.5 truncate font-mono text-[11px] text-slate-500">{m.model_key} · {m.dimension}d</p>
                </div>
                <Badge tone={m.kind === "provider" ? "pink" : "cyan"}>{m.kind}</Badge>
                <button
                  onClick={() => toggle(m.id)}
                  className={`relative h-6 w-11 rounded-full transition-colors ${m.is_active ? "bg-brand" : "bg-base-600"}`}
                >
                  <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white transition-all ${m.is_active ? "left-[22px]" : "left-0.5"}`} />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Inference logs */}
        <div className="card p-5">
          <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Activity className="h-4 w-4 text-accent-cyan" /> Inference log
          </h2>
          <div className="max-h-[420px] space-y-2 overflow-y-auto">
            {logs.map((l: any) => (
              <div key={l.id} className="flex items-center gap-3 rounded-lg bg-base-800/40 px-3.5 py-2.5">
                <span className={`h-2 w-2 shrink-0 rounded-full ${l.status === "success" ? "bg-emerald-400" : "bg-red-400"}`} />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm text-slate-300">{l.provider_name || "local"} · {l.model || "—"}</p>
                  <p className="text-[11px] text-slate-500">{titleCase(l.kind)} · {timeAgo(l.created_at)}</p>
                </div>
                <div className="text-right text-[11px] text-slate-500">
                  <p>{l.total_tokens} tok</p>
                  <p>{l.latency_ms}ms</p>
                </div>
              </div>
            ))}
            {!logs.length && (
              <p className="py-10 text-center text-sm text-slate-500">
                No inference calls yet — ask the assistant or run a prompt.
              </p>
            )}
          </div>
        </div>
      </div>

      {addOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4" onClick={() => setAddOpen(false)}>
          <div className="card w-full max-w-md p-6" onClick={(e) => e.stopPropagation()}>
            <h3 className="mb-4 text-lg font-semibold text-slate-100">Register embedding model</h3>
            <div className="space-y-3">
              <div><label className="label">Name</label><input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
              <div><label className="label">Model key</label><input className="input font-mono !text-xs" value={form.model_key} onChange={(e) => setForm({ ...form, model_key: e.target.value })} /></div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label">Kind</label>
                  <select className="input" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
                    <option value="local">Local</option>
                    <option value="provider">Provider</option>
                  </select>
                </div>
                <div><label className="label">Dimension</label><input type="number" className="input" value={form.dimension} onChange={(e) => setForm({ ...form, dimension: Number(e.target.value) })} /></div>
              </div>
            </div>
            <div className="mt-5 flex justify-end gap-3">
              <button className="btn-secondary" onClick={() => setAddOpen(false)}>Cancel</button>
              <button className="btn-primary" onClick={() => { setModels((m) => [...m, { ...form, id: Date.now(), is_active: false }]); setAddOpen(false); toast("success", "Model registered"); }}>Add model</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
