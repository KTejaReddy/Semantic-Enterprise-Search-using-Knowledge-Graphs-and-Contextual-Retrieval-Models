import { BarChart3, FileBarChart, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { useCreateReport, useReports } from "@/lib/queries";
import { Badge, EmptyState, Modal, PageLoader, toast } from "@/components/ui";
import { formatDate, titleCase } from "@/lib/utils";

export function ReportsPage() {
  const { data: reports, isLoading, refetch } = useReports();
  const create = useCreateReport();
  const [formOpen, setFormOpen] = useState(false);
  const [viewing, setViewing] = useState<any>(null);
  const [form, setForm] = useState({ title: "", report_type: "knowledge", description: "", days: 30 });

  const submit = async () => {
    if (!form.title.trim()) return toast("error", "Title required");
    await create.mutateAsync({
      title: form.title,
      report_type: form.report_type,
      description: form.description,
      config: { days: Number(form.days) },
    });
    toast("success", "Report generated");
    setFormOpen(false);
  };

  const remove = async (id: number) => {
    await api.delete(`/analytics/reports/${id}`);
    toast("success", "Report deleted");
    refetch();
  };

  if (isLoading) return <PageLoader />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Reports</h1>
          <p className="mt-1 text-sm text-slate-500">Snapshot platform intelligence into shareable reports.</p>
        </div>
        <button className="btn-primary" onClick={() => setFormOpen(true)}>
          <Plus className="h-4 w-4" /> Generate report
        </button>
      </div>

      {!reports?.length ? (
        <div className="card">
          <EmptyState
            icon={<FileBarChart className="h-10 w-10" />}
            title="No reports yet"
            subtitle="Generate knowledge, search, usage or duplicate reports from live analytics."
            action={
              <button className="btn-primary" onClick={() => setFormOpen(true)}>
                <Plus className="h-4 w-4" /> Generate your first report
              </button>
            }
          />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {reports.map((r: any) => (
            <div key={r.id} className="card flex flex-col p-5 transition-all hover:border-brand/40">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-cyan/10">
                    <BarChart3 className="h-5 w-5 text-accent-cyan" />
                  </div>
                  <div>
                    <p className="font-semibold text-slate-100">{r.title}</p>
                    <p className="text-xs text-slate-500">{titleCase(r.report_type)} · {formatDate(r.created_at)}</p>
                  </div>
                </div>
                <Badge tone="cyan">{r.data?.summary ? "ready" : "snapshot"}</Badge>
              </div>
              {r.description && <p className="mt-3 text-xs text-slate-500">{r.description}</p>}
              <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-base-800/50 py-2">
                  <p className="text-lg font-bold text-slate-200">{r.data?.summary?.documents ?? "—"}</p>
                  <p className="text-[10px] text-slate-500">Documents</p>
                </div>
                <div className="rounded-lg bg-base-800/50 py-2">
                  <p className="text-lg font-bold text-slate-200">{r.data?.summary?.entities ?? "—"}</p>
                  <p className="text-[10px] text-slate-500">Entities</p>
                </div>
                <div className="rounded-lg bg-base-800/50 py-2">
                  <p className="text-lg font-bold text-slate-200">{r.data?.summary?.relationships ?? "—"}</p>
                  <p className="text-[10px] text-slate-500">Relationships</p>
                </div>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-base-700/50 pt-3">
                <button className="btn-secondary !py-1.5 text-xs" onClick={() => setViewing(r)}>View data</button>
                <button className="rounded-lg p-2 text-slate-500 hover:bg-red-500/10 hover:text-accent-red" onClick={() => remove(r.id)}>
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={formOpen} onClose={() => setFormOpen(false)} title="Generate report" footer={
        <>
          <button className="btn-secondary" onClick={() => setFormOpen(false)}>Cancel</button>
          <button className="btn-primary" disabled={create.isPending} onClick={submit}>Generate</button>
        </>
      }>
        <div className="space-y-4">
          <div><label className="label">Title</label><input className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Type</label>
              <select className="input" value={form.report_type} onChange={(e) => setForm({ ...form, report_type: e.target.value })}>
                {["knowledge", "search", "usage", "duplicates", "custom"].map((t) => (
                  <option key={t} value={t}>{titleCase(t)}</option>
                ))}
              </select>
            </div>
            <div><label className="label">Days</label><input type="number" min="1" max="365" className="input" value={form.days} onChange={(e) => setForm({ ...form, days: Number(e.target.value) })} /></div>
          </div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
        </div>
      </Modal>

      <Modal open={!!viewing} onClose={() => setViewing(null)} title={viewing?.title ?? "Report"} width="max-w-2xl">
        <pre className="max-h-[60vh] overflow-auto rounded-xl bg-base-900/70 p-4 font-mono text-xs leading-relaxed text-slate-300">
          {JSON.stringify(viewing?.data ?? {}, null, 2)}
        </pre>
      </Modal>
    </div>
  );
}
