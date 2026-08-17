import { motion } from "framer-motion";
import {
  Activity, CheckCircle2, KeyRound, Pencil, Plus, Plug, Power, ShieldCheck, Trash2, XCircle,
} from "lucide-react";
import { useState } from "react";
import {
  useProviderMutations, useProviderTypes, useProviders,
} from "@/lib/queries";
import { Badge, ConfirmDialog, EmptyState, Modal, PageLoader, Spinner, toast } from "@/components/ui";
import { timeAgo, titleCase } from "@/lib/utils";
import type { Provider } from "@/lib/types";

export function ProvidersPage() {
  const { data: providers, isLoading } = useProviders();
  const { data: types } = useProviderTypes();
  const mut = useProviderMutations();
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Provider | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Provider | null>(null);
  const [testing, setTesting] = useState<number | null>(null);
  const [testResult, setTestResult] = useState<Record<number, { ok: boolean; message: string; latency_ms: number }>>({});

  if (isLoading) return <PageLoader />;

  const test = async (p: Provider) => {
    setTesting(p.id);
    try {
      const res = await mut.test.mutateAsync({ provider_id: p.id });
      setTestResult((r) => ({ ...r, [p.id]: res }));
      toast(res.ok ? "success" : "error", res.message);
    } finally {
      setTesting(null);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">AI Providers</h1>
          <p className="mt-1 text-sm text-slate-500">
            Bring Your Own Key — API keys are encrypted at rest and never returned.
          </p>
        </div>
        <button className="btn-primary" onClick={() => { setEditing(null); setFormOpen(true); }}>
          <Plus className="h-4 w-4" /> Add provider
        </button>
      </div>

      {!providers?.length ? (
        <div className="card">
          <EmptyState
            icon={<Plug className="h-10 w-10" />}
            title="No AI providers configured"
            subtitle="Connect OpenAI, Claude, Gemini, Groq, DeepSeek, Ollama or any OpenAI-compatible endpoint."
            action={
              <button className="btn-primary" onClick={() => setFormOpen(true)}>
                <Plus className="h-4 w-4" /> Connect your first provider
              </button>
            }
          />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {providers.map((p) => (
            <motion.div
              key={p.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className={`card p-5 transition-all hover:border-brand/40 ${p.is_default ? "border-brand/40 shadow-glow-sm" : ""}`}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand/30 to-accent-cyan/20">
                    <Plug className="h-5 w-5 text-brand-light" />
                  </div>
                  <div>
                    <p className="font-semibold text-slate-100">{p.name}</p>
                    <p className="text-xs text-slate-500">{titleCase(p.provider_type)}</p>
                  </div>
                </div>
                {p.is_default && <Badge tone="brand">Default</Badge>}
              </div>

              <div className="mt-4 space-y-2 text-xs">
                <div className="flex items-center gap-2 text-slate-400">
                  <KeyRound className="h-3.5 w-3.5 text-slate-600" />
                  <span className="font-mono">{p.api_key_masked || "No key (Ollama)"}</span>
                </div>
                <div className="flex items-center gap-2 text-slate-400">
                  <Activity className="h-3.5 w-3.5 text-slate-600" />
                  <span>
                    {p.last_status === "ok" && <span className="text-emerald-400">Healthy</span>}
                    {p.last_status === "error" && <span className="text-red-400">Error — {p.last_error.slice(0, 50)}</span>}
                    {p.last_status === "unknown" && <span className="text-slate-500">Not tested yet</span>}
                    {p.last_checked_at ? ` · ${timeAgo(p.last_checked_at)}` : ""}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {p.supports_chat && <Badge tone="cyan">Chat</Badge>}
                  {p.supports_embeddings && <Badge tone="emerald">Embeddings</Badge>}
                  {p.supports_vision && <Badge tone="pink">Vision</Badge>}
                  {!p.is_active && <Badge tone="red">Inactive</Badge>}
                </div>
              </div>

              {testResult[p.id] && (
                <div
                  className={`mt-3 flex items-center gap-2 rounded-lg px-3 py-2 text-xs ${
                    testResult[p.id].ok ? "bg-emerald-500/10 text-emerald-400" : "bg-red-500/10 text-red-400"
                  }`}
                >
                  {testResult[p.id].ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />}
                  {testResult[p.id].message} ({testResult[p.id].latency_ms}ms)
                </div>
              )}

              <div className="mt-4 flex items-center justify-between border-t border-base-700/50 pt-3">
                <button
                  className="btn-secondary !py-1.5 text-xs"
                  onClick={() => test(p)}
                  disabled={testing === p.id}
                >
                  {testing === p.id ? <Spinner className="h-3.5 w-3.5" /> : <ShieldCheck className="h-3.5 w-3.5" />}
                  Test connection
                </button>
                <div className="flex gap-1">
                  <button
                    className="rounded-lg p-2 text-slate-500 hover:bg-base-700 hover:text-slate-200"
                    onClick={() => { setEditing(p); setFormOpen(true); }}
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    className="rounded-lg p-2 text-slate-500 hover:bg-red-500/10 hover:text-accent-red"
                    onClick={() => setDeleteTarget(p)}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}

      <ProviderForm
        open={formOpen}
        onClose={() => setFormOpen(false)}
        editing={editing}
        types={types ?? []}
        onSave={async (payload) => {
          if (editing) {
            await mut.update.mutateAsync({ id: editing.id, payload });
            toast("success", "Provider updated");
          } else {
            await mut.create.mutateAsync(payload);
            toast("success", "Provider connected");
          }
          setFormOpen(false);
        }}
      />
      <ConfirmDialog
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete provider"
        message={`Delete "${deleteTarget?.name}"? Models using this provider will fall back to local processing.`}
        danger
        confirmLabel="Delete"
        onConfirm={() => {
          if (deleteTarget) {
            mut.remove.mutate(deleteTarget.id);
            toast("success", "Provider deleted");
          }
        }}
      />
    </div>
  );
}

function ProviderForm({
  open, onClose, editing, types, onSave,
}: {
  open: boolean;
  onClose: () => void;
  editing: Provider | null;
  types: Record<string, any>[];
  onSave: (payload: Record<string, any>) => Promise<void>;
}) {
  const [type, setType] = useState(editing?.provider_type ?? "openai");
  const [form, setForm] = useState({
    name: editing?.name ?? "",
    api_key: "",
    base_url: editing?.base_url ?? "",
    is_default: editing?.is_default ?? false,
    supports_chat: editing?.supports_chat ?? true,
    supports_embeddings: editing?.supports_embeddings ?? false,
    supports_vision: editing?.supports_vision ?? false,
  });
  const [saving, setSaving] = useState(false);
  const selectedType = types.find((t) => t.type === type);

  const submit = async () => {
    if (!form.name.trim()) return toast("error", "Name is required");
    setSaving(true);
    try {
      await onSave({
        name: form.name,
        provider_type: type,
        api_key: form.api_key,
        base_url: form.base_url || selectedType?.base_url,
        is_default: form.is_default,
        supports_chat: form.supports_chat,
        supports_embeddings: form.supports_embeddings,
        supports_vision: form.supports_vision,
        config: {},
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={editing ? `Edit ${editing.name}` : "Connect AI provider"}
      width="max-w-xl"
      footer={
        <>
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" disabled={saving} onClick={submit}>
            {saving ? <Spinner className="h-4 w-4" /> : <Plug className="h-4 w-4" />}
            {editing ? "Save changes" : "Connect provider"}
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="label">Provider type</label>
            <select className="input" value={type} onChange={(e) => { setType(e.target.value); setForm({ ...form, name: "" }); }} disabled={!!editing}>
              {types.map((t) => (
                <option key={t.type} value={t.type}>{titleCase(t.type)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Display name</label>
            <input
              className="input"
              placeholder={`My ${titleCase(type)}`}
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>
        </div>

        <div>
          <label className="label">API key {editing && <span className="normal-case text-slate-600">(leave blank to keep existing — stored encrypted)</span>}</label>
          <div className="relative">
            <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="password"
              className="input !pl-10 font-mono"
              placeholder={editing ? "•••••••••••••• (unchanged)" : "sk-…"}
              value={form.api_key}
              onChange={(e) => setForm({ ...form, api_key: e.target.value })}
            />
          </div>
          {type === "ollama" && (
            <p className="mt-1.5 text-xs text-slate-500">Ollama runs locally — no API key required.</p>
          )}
        </div>

        <div>
          <label className="label">Base URL</label>
          <input
            className="input font-mono !text-xs"
            placeholder={selectedType?.base_url ?? "https://api.example.com/v1"}
            value={form.base_url || selectedType?.base_url || ""}
            onChange={(e) => setForm({ ...form, base_url: e.target.value })}
          />
        </div>

        <div className="space-y-2 rounded-xl border border-base-700 bg-base-800/40 p-4">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-400">Capabilities</p>
          {[
            ["supports_chat", "Chat completions", form.supports_chat, (v: boolean) => setForm({ ...form, supports_chat: v })],
            ["supports_embeddings", "Embeddings", form.supports_embeddings, (v: boolean) => setForm({ ...form, supports_embeddings: v })],
            ["supports_vision", "Vision (image input)", form.supports_vision, (v: boolean) => setForm({ ...form, supports_vision: v })],
          ].map(([key, label, val, setter]: any[]) => (
            <label key={key} className="flex cursor-pointer items-center justify-between py-1 text-sm text-slate-300">
              {label}
              <input type="checkbox" checked={val} onChange={(e) => setter(e.target.checked)} className="h-4 w-4 accent-brand" />
            </label>
          ))}
        </div>

        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-brand/30 bg-brand/5 p-3.5 text-sm text-slate-200">
          <span className="flex items-center gap-2">
            <Power className="h-4 w-4 text-brand-light" /> Set as default provider
          </span>
          <input type="checkbox" checked={form.is_default} onChange={(e) => setForm({ ...form, is_default: e.target.checked })} className="h-4 w-4 accent-brand" />
        </label>
      </div>
    </Modal>
  );
}
