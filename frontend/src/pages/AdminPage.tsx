import {
  Activity, KeyRound, ScrollText, Shield, Users, Wrench,
} from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { useAuditLogs, useJobs, useRoles, useUserMutations, useUsers } from "@/lib/queries";
import { Badge, ConfirmDialog, Modal, PageLoader, ProgressBar, Spinner, toast } from "@/components/ui";
import { formatDateTime, titleCase } from "@/lib/utils";

export function AdminPage() {
  const [tab, setTab] = useState<"users" | "roles" | "audit" | "jobs" | "system">("users");

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Admin Console</h1>
        <p className="mt-1 text-sm text-slate-500">Users, roles, permissions, audit logs and platform health.</p>
      </div>

      <div className="flex flex-wrap gap-1 rounded-xl bg-base-800/60 p-1">
        {([
          ["users", "Users", Users],
          ["roles", "Roles & Permissions", Shield],
          ["audit", "Audit Logs", ScrollText],
          ["jobs", "Jobs", Wrench],
          ["system", "System Health", Activity],
        ] as const).map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all ${
              tab === key ? "bg-brand text-white shadow-glow-sm" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>

      {tab === "users" && <UsersTab />}
      {tab === "roles" && <RolesTab />}
      {tab === "audit" && <AuditTab />}
      {tab === "jobs" && <JobsTab />}
      {tab === "system" && <SystemTab />}
    </div>
  );
}

// ---------------------------------------------------------------------------
function UsersTab() {
  const { data: users, isLoading } = useUsers();
  const mut = useUserMutations();
  const { data: roles } = useRoles();
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState({ email: "", full_name: "", password: "", role_code: "analyst", department: "" });

  if (isLoading) return <PageLoader />;

  const toggleActive = async (u: any) => {
    await mut.update.mutateAsync({ id: u.id, payload: { is_active: !u.is_active } });
    toast("success", `${u.full_name} ${u.is_active ? "deactivated" : "activated"}`);
  };

  return (
    <>
      <div className="flex justify-end">
        <button className="btn-primary" onClick={() => setFormOpen(true)}>Add user</button>
      </div>
      <div className="card overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-base-700/60 bg-base-800/40">
              <th className="table-head">User</th>
              <th className="table-head hidden md:table-cell">Role</th>
              <th className="table-head hidden lg:table-cell">Department</th>
              <th className="table-head hidden lg:table-cell">Last login</th>
              <th className="table-head">Status</th>
              <th className="table-head text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {(users ?? []).map((u) => (
              <tr key={u.id} className="border-b border-base-700/30 transition-colors hover:bg-base-800/50">
                <td className="table-cell">
                  <div className="flex items-center gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold text-white" style={{ background: u.avatar_color || "#6366f1" }}>
                      {u.full_name.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase()}
                    </div>
                    <div>
                      <p className="font-medium text-slate-200">{u.full_name}</p>
                      <p className="text-xs text-slate-500">{u.email}</p>
                    </div>
                  </div>
                </td>
                <td className="table-cell hidden md:table-cell">
                  <Badge tone={u.role?.code === "admin" ? "red" : u.role?.code === "knowledge_manager" ? "brand" : u.role?.code === "ai_engineer" ? "pink" : "cyan"}>
                    {u.role?.name ?? u.role_code}
                  </Badge>
                </td>
                <td className="table-cell hidden text-slate-400 lg:table-cell">{u.department || "—"}</td>
                <td className="table-cell hidden text-slate-400 lg:table-cell">{formatDateTime(u.last_login_at)}</td>
                <td className="table-cell">
                  <span className={`badge border ${u.is_active ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400" : "border-red-500/30 bg-red-500/10 text-red-400"}`}>
                    {u.is_active ? "Active" : "Disabled"}
                  </span>
                </td>
                <td className="table-cell text-right">
                  <button className="rounded-lg px-2 py-1 text-xs text-slate-500 hover:text-slate-200" onClick={() => toggleActive(u)}>
                    Toggle
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={formOpen} onClose={() => setFormOpen(false)} title="Create user" footer={
        <>
          <button className="btn-secondary" onClick={() => setFormOpen(false)}>Cancel</button>
          <button
            className="btn-primary"
            disabled={mut.create.isPending}
            onClick={async () => {
              try {
                await mut.create.mutateAsync(form);
                toast("success", "User created");
                setFormOpen(false);
              } catch (e: any) {
                toast("error", e?.response?.data?.detail || "Failed");
              }
            }}
          >
            Create user
          </button>
        </>
      }>
        <div className="space-y-3">
          <div><label className="label">Full name</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
          <div><label className="label">Email</label><input type="email" className="input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          <div><label className="label">Password</label><input type="password" className="input" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
          <div>
            <label className="label">Role</label>
            <select className="input" value={form.role_code} onChange={(e) => setForm({ ...form, role_code: e.target.value })}>
              {(roles ?? []).map((r: any) => <option key={r.code} value={r.code}>{r.name}</option>)}
            </select>
          </div>
          <div><label className="label">Department</label><input className="input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} /></div>
        </div>
      </Modal>
    </>
  );
}

// ---------------------------------------------------------------------------
function RolesTab() {
  const { data: roles, isLoading } = useRoles();
  const [expanded, setExpanded] = useState<string | null>(null);

  if (isLoading) return <PageLoader />;

  return (
    <div className="grid gap-4 md:grid-cols-2">
      {(roles ?? []).map((r: any) => (
        <div key={r.id} className={`card p-5 ${r.code === "admin" ? "border-brand/30" : ""}`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand/10">
                <KeyRound className="h-5 w-5 text-brand-light" />
              </div>
              <div>
                <p className="font-semibold text-slate-100">{r.name}</p>
                <p className="font-mono text-[11px] text-slate-500">{r.code}</p>
              </div>
            </div>
            <Badge tone={r.is_system ? "cyan" : "slate"}>{r.permissions.length} permissions</Badge>
          </div>
          <p className="mt-3 text-xs text-slate-500">{r.description}</p>
          <button
            className="mt-3 text-xs font-medium text-brand-light hover:underline"
            onClick={() => setExpanded(expanded === r.code ? null : r.code)}
          >
            {expanded === r.code ? "Hide permissions" : "View permissions"}
          </button>
          {expanded === r.code && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {r.permissions.map((p: string) => (
                <span key={p} className="badge border border-base-600 bg-base-800 text-slate-400">{p}</span>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
function AuditTab() {
  const { data: logs, isLoading } = useAuditLogs();
  if (isLoading) return <PageLoader />;
  return (
    <div className="card overflow-hidden">
      <table className="w-full">
        <thead>
          <tr className="border-b border-base-700/60 bg-base-800/40">
            <th className="table-head">Time</th>
            <th className="table-head">Action</th>
            <th className="table-head">User</th>
            <th className="table-head hidden md:table-cell">Resource</th>
            <th className="table-head">Status</th>
          </tr>
        </thead>
        <tbody>
          {(logs ?? []).map((l) => (
            <tr key={l.id} className="border-b border-base-700/30 hover:bg-base-800/40">
              <td className="table-cell whitespace-nowrap text-slate-400">{formatDateTime(l.created_at)}</td>
              <td className="table-cell">
                <code className="rounded bg-base-800 px-1.5 py-0.5 font-mono text-xs text-cyan-300">{l.action}</code>
              </td>
              <td className="table-cell text-slate-300">{l.user_email || "—"}</td>
              <td className="table-cell hidden text-slate-500 md:table-cell">{l.resource_type}{l.resource_id ? ` #${l.resource_id}` : ""}</td>
              <td className="table-cell">
                <span className={`badge border ${l.status === "success" ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400" : "border-red-500/30 bg-red-500/10 text-red-400"}`}>
                  {l.status}
                </span>
              </td>
            </tr>
          ))}
          {!logs?.length && <tr><td colSpan={5} className="table-cell py-10 text-center text-slate-500">No audit events</td></tr>}
        </tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------------------------
function JobsTab() {
  const { data: jobs, isLoading } = useJobs();
  if (isLoading) return <PageLoader />;
  return (
    <div className="card overflow-hidden">
      <table className="w-full">
        <thead>
          <tr className="border-b border-base-700/60 bg-base-800/40">
            <th className="table-head">Task</th>
            <th className="table-head">Status</th>
            <th className="table-head w-64">Progress</th>
            <th className="table-head hidden lg:table-cell">Message</th>
            <th className="table-head">Updated</th>
          </tr>
        </thead>
        <tbody>
          {(jobs ?? []).map((j) => (
            <tr key={j.id} className="border-b border-base-700/30 hover:bg-base-800/40">
              <td className="table-cell"><code className="rounded bg-base-800 px-1.5 py-0.5 font-mono text-xs text-slate-300">{j.task_name}</code></td>
              <td className="table-cell">
                <Badge tone={j.status === "done" ? "emerald" : j.status === "failed" ? "red" : j.status === "running" ? "cyan" : "amber"}>{j.status}</Badge>
              </td>
              <td className="table-cell"><ProgressBar value={j.progress} /></td>
              <td className="table-cell hidden max-w-xs truncate text-slate-500 lg:table-cell">{j.message}</td>
              <td className="table-cell whitespace-nowrap text-slate-400">{formatDateTime(j.updated_at)}</td>
            </tr>
          ))}
          {!jobs?.length && <tr><td colSpan={5} className="table-cell py-10 text-center text-slate-500">No jobs yet</td></tr>}
        </tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------------------------
function SystemTab() {
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const check = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/health/system");
      setHealth(data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="card p-5">
        <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
          <Activity className="h-4 w-4 text-accent-emerald" /> System health
        </h2>
        <button className="btn-secondary !py-1.5 text-xs" onClick={check} disabled={loading}>
          {loading ? <Spinner className="h-3.5 w-3.5" /> : <Activity className="h-3.5 w-3.5" />} Run health check
        </button>
        {health && (
          <div className="mt-4 space-y-2">
            {[
              ["Status", health.status, "emerald"],
              ["Environment", health.environment, "cyan"],
              ["Python", health.python, "slate"],
              ["Platform", health.platform, "slate"],
              ["Vector backend", health.vector_backend, "pink"],
              ["Database", health.database, "brand"],
              ["Storage", health.storage, "amber"],
            ].map(([k, v, tone]: any[]) => (
              <div key={k} className="flex items-center justify-between rounded-lg bg-base-800/40 px-3.5 py-2">
                <span className="text-xs text-slate-500">{k}</span>
                <Badge tone={tone}>{String(v)}</Badge>
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="card p-5">
        <h2 className="mb-4 text-sm font-semibold text-slate-200">Platform architecture</h2>
        <div className="space-y-3 text-sm text-slate-400">
          <p><Badge tone="brand">API</Badge> FastAPI · SQLAlchemy · Pydantic v2</p>
          <p><Badge tone="cyan">Retrieval</Badge> Hybrid — BM25 keyword + dense vectors + graph reasoning</p>
          <p><Badge tone="pink">Graph</Badge> NetworkX analytics · interactive React Flow explorer</p>
          <p><Badge tone="emerald">AI</Badge> BYOK providers (OpenAI · Claude · Gemini · Ollama …)</p>
          <p><Badge tone="amber">Security</Badge> JWT · RBAC · Fernet-encrypted keys · audit logs</p>
        </div>
      </div>
    </div>
  );
}
