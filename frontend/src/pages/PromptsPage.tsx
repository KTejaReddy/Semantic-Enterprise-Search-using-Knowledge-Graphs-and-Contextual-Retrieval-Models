import {
  Bot, Check, Copy, Play, Plus, Terminal, Trash2, Variable,
} from "lucide-react";
import { useState } from "react";
import { usePromptMutations, usePrompts, useProviders } from "@/lib/queries";
import { Badge, ConfirmDialog, EmptyState, Modal, PageLoader, Spinner, toast } from "@/components/ui";
import { titleCase } from "@/lib/utils";
import type { PromptTemplate } from "@/lib/types";

export function PromptsPage() {
  const { data: prompts, isLoading } = usePrompts();
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<PromptTemplate | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<PromptTemplate | null>(null);
  const [runTarget, setRunTarget] = useState<PromptTemplate | null>(null);
  const mut = usePromptMutations();

  if (isLoading) return <PageLoader />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Prompt Studio</h1>
          <p className="mt-1 text-sm text-slate-500">
            Design, version and run prompt templates against your connected AI providers.
          </p>
        </div>
        <button className="btn-primary" onClick={() => { setEditing(null); setFormOpen(true); }}>
          <Plus className="h-4 w-4" /> New prompt
        </button>
      </div>

      {!prompts?.length ? (
        <div className="card">
          <EmptyState
            icon={<Bot className="h-10 w-10" />}
            title="No prompts yet"
            subtitle="Create reusable prompt templates with variables like {question} or {context}."
            action={
              <button className="btn-primary" onClick={() => setFormOpen(true)}>
                <Plus className="h-4 w-4" /> Create first prompt
              </button>
            }
          />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {prompts.map((p) => (
            <div key={p.id} className="card flex flex-col p-5 transition-all hover:border-brand/40">
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-semibold text-slate-100">{p.name}</p>
                  <p className="mt-0.5 text-xs text-slate-500">{p.description || p.purpose}</p>
                </div>
                <Badge tone={p.is_builtin ? "cyan" : "brand"}>{p.purpose}</Badge>
              </div>
              <pre className="mt-3 max-h-28 flex-1 overflow-hidden rounded-lg bg-base-900/70 p-3 font-mono text-[11px] leading-relaxed text-slate-400">
                {p.template.slice(0, 220)}
                {p.template.length > 220 ? "…" : ""}
              </pre>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {p.variables.map((v) => (
                  <span key={v} className="chip border-base-700 text-[11px] text-slate-500">
                    <Variable className="h-3 w-3" /> {v}
                  </span>
                ))}
                {!p.variables.length && <span className="text-[11px] text-slate-600">No variables</span>}
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-base-700/50 pt-3">
                <button className="btn-secondary !py-1.5 text-xs" onClick={() => setRunTarget(p)}>
                  <Play className="h-3.5 w-3.5 text-emerald-400" /> Run
                </button>
                <div className="flex gap-1">
                  <button className="rounded-lg p-2 text-slate-500 hover:bg-base-700 hover:text-slate-200" onClick={() => { setEditing(p); setFormOpen(true); }}>
                    <Copy className="h-3.5 w-3.5" />
                  </button>
                  {!p.is_builtin && (
                    <button className="rounded-lg p-2 text-slate-500 hover:bg-red-500/10 hover:text-accent-red" onClick={() => setDeleteTarget(p)}>
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <PromptForm open={formOpen} onClose={() => setFormOpen(false)} editing={editing} onSave={async (payload) => {
        if (editing) {
          await mut.update.mutateAsync({ id: editing.id, payload });
          toast("success", "Prompt updated");
        } else {
          await mut.create.mutateAsync(payload);
          toast("success", "Prompt created");
        }
        setFormOpen(false);
      }} />
      <RunModal prompt={runTarget} onClose={() => setRunTarget(null)} />
      <ConfirmDialog
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete prompt"
        message={`Delete "${deleteTarget?.name}"? This cannot be undone.`}
        danger
        confirmLabel="Delete"
        onConfirm={() => {
          if (deleteTarget) {
            mut.remove.mutate(deleteTarget.id);
            toast("success", "Prompt deleted");
          }
        }}
      />
    </div>
  );
}

function PromptForm({
  open, onClose, editing, onSave,
}: { open: boolean; onClose: () => void; editing: PromptTemplate | null; onSave: (p: Record<string, any>) => Promise<void> }) {
  const [form, setForm] = useState({
    name: editing?.name ?? "",
    description: editing?.description ?? "",
    purpose: editing?.purpose ?? "qa",
    template: editing?.template ?? "Answer the following question using the context:\n\nContext: {context}\n\nQuestion: {question}",
    variables: (editing?.variables ?? []).join(", "),
    system_prompt: editing?.system_prompt ?? "You are a precise, helpful enterprise assistant.",
    temperature: editing?.temperature ?? 0.3,
    max_tokens: editing?.max_tokens ?? 1024,
    is_public: editing?.is_public ?? true,
  });
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    if (!form.name.trim() || !form.template.trim()) return toast("error", "Name and template are required");
    setSaving(true);
    try {
      await onSave({
        ...form,
        variables: form.variables.split(",").map((v) => v.trim()).filter(Boolean),
        temperature: Number(form.temperature),
        max_tokens: Number(form.max_tokens),
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={editing ? `Edit ${editing.name}` : "New prompt template"} width="max-w-2xl"
      footer={
        <>
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" disabled={saving} onClick={submit}>{saving ? <Spinner className="h-4 w-4" /> : <Check className="h-4 w-4" />} Save prompt</button>
        </>
      }>
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <div><label className="label">Name</label><input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
          <div>
            <label className="label">Purpose</label>
            <select className="input" value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.target.value })}>
              {["qa", "summary", "extract", "rewrite", "classify", "generate"].map((p) => (
                <option key={p} value={p}>{titleCase(p)}</option>
              ))}
            </select>
          </div>
        </div>
        <div><label className="label">Description</label><input className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
        <div>
          <label className="label">Template <span className="normal-case text-slate-600">— use {"{variable}"} placeholders</span></label>
          <textarea className="input font-mono !text-xs" rows={6} value={form.template} onChange={(e) => setForm({ ...form, template: e.target.value })} />
        </div>
        <div>
          <label className="label">Variables (comma-separated)</label>
          <input className="input font-mono !text-xs" placeholder="context, question, document" value={form.variables} onChange={(e) => setForm({ ...form, variables: e.target.value })} />
        </div>
        <div><label className="label">System prompt</label><textarea className="input font-mono !text-xs" rows={2} value={form.system_prompt} onChange={(e) => setForm({ ...form, system_prompt: e.target.value })} /></div>
        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="label">Temperature</label>
            <input type="number" step="0.1" min="0" max="2" className="input" value={form.temperature} onChange={(e) => setForm({ ...form, temperature: Number(e.target.value) })} />
          </div>
          <div>
            <label className="label">Max tokens</label>
            <input type="number" min="16" className="input" value={form.max_tokens} onChange={(e) => setForm({ ...form, max_tokens: Number(e.target.value) })} />
          </div>
          <div className="flex items-end pb-1">
            <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-300">
              <input type="checkbox" checked={form.is_public} onChange={(e) => setForm({ ...form, is_public: e.target.checked })} className="h-4 w-4 accent-brand" />
              Public
            </label>
          </div>
        </div>
      </div>
    </Modal>
  );
}

function RunModal({ prompt, onClose }: { prompt: PromptTemplate | null; onClose: () => void }) {
  const mut = usePromptMutations();
  const { data: providers } = useProviders();
  const [vars, setVars] = useState<Record<string, string>>({});
  const [providerId, setProviderId] = useState<number | undefined>();
  const [output, setOutput] = useState<string | null>(null);
  const [meta, setMeta] = useState<any>(null);

  if (!prompt) return null;

  const run = async () => {
    setOutput("Running…");
    try {
      const res = await mut.run.mutateAsync({ prompt_id: prompt.id, variables: vars, provider_id: providerId });
      setOutput(res.output);
      setMeta(res);
    } catch (e: any) {
      setOutput(e?.response?.data?.detail || "Run failed — configure an AI provider first.");
    }
  };

  return (
    <Modal open={!!prompt} onClose={onClose} title={`Run: ${prompt.name}`} width="max-w-2xl"
      footer={
        <>
          <button className="btn-secondary" onClick={onClose}>Close</button>
          <button className="btn-primary" onClick={run} disabled={mut.run.isPending}>
            <Play className="h-4 w-4" /> Run prompt
          </button>
        </>
      }>
      <div className="space-y-4">
        {providers?.length ? (
          <div>
            <label className="label">Provider</label>
            <select className="input" value={providerId ?? ""} onChange={(e) => setProviderId(e.target.value ? Number(e.target.value) : undefined)}>
              <option value="">Default provider</option>
              {providers.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
        ) : (
          <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-400">
            No AI provider configured — add one in AI Providers to run prompts.
          </p>
        )}
        {prompt.variables.length > 0 && (
          <div>
            <label className="label">Variables</label>
            <div className="space-y-2">
              {prompt.variables.map((v) => (
                <input key={v} className="input font-mono !text-xs" placeholder={`{${v}}`} value={vars[v] ?? ""} onChange={(e) => setVars({ ...vars, [v]: e.target.value })} />
              ))}
            </div>
          </div>
        )}
        {output !== null && (
          <div>
            <div className="mb-2 flex items-center justify-between">
              <label className="label !mb-0">Output</label>
              {meta && (
                <span className="text-[11px] text-slate-500">
                  {meta.provider_name} · {meta.model} · {meta.latency_ms}ms · {meta.tokens_used} tokens
                </span>
              )}
            </div>
            <pre className="max-h-64 overflow-y-auto whitespace-pre-wrap rounded-lg bg-base-900/80 p-4 font-mono text-xs leading-relaxed text-slate-300">
              {output}
            </pre>
          </div>
        )}
      </div>
    </Modal>
  );
}
