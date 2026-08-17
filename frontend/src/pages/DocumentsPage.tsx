import { motion } from "framer-motion";
import {
  CloudUpload, FileText, Filter, Plus, RefreshCw, Search, Trash2,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  useDeleteDocument, useDocumentFilters, useDocuments, useReprocessDocument,
  useUploadDocument, useCreateDocument,
} from "@/lib/queries";
import { Badge, ConfirmDialog, EmptyState, Modal, PageLoader, ProgressBar, toast } from "@/components/ui";
import { formatBytes, formatDate, STATUS_STYLES, titleCase } from "@/lib/utils";
import type { DocumentItem } from "@/lib/types";

export function DocumentsPage() {
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { data, isLoading } = useDocuments({ q, category, status, page, page_size: 12 });
  const filters = useDocumentFilters();
  const deleteDoc = useDeleteDocument();
  const reprocess = useReprocessDocument();
  const [uploadOpen, setUploadOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<DocumentItem | null>(null);
  const [createOpen, setCreateOpen] = useState(false);

  const filtered = useMemo(() => data?.items ?? [], [data]);

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Document Management</h1>
          <p className="mt-1 text-sm text-slate-500">
            Ingest PDFs, DOCX, spreadsheets, markdown & text — automatically extracted into the knowledge graph.
          </p>
        </div>
        <div className="flex gap-3">
          <button className="btn-secondary" onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" /> New document
          </button>
          <button className="btn-primary" onClick={() => setUploadOpen(true)}>
            <CloudUpload className="h-4 w-4" /> Upload files
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card flex flex-wrap items-center gap-3 p-4">
        <div className="relative min-w-56 flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            className="input !pl-10"
            placeholder="Search documents…"
            value={q}
            onChange={(e) => { setQ(e.target.value); setPage(1); }}
          />
        </div>
        <select className="input !w-44" value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }}>
          <option value="">All categories</option>
          {(filters.data?.categories ?? []).map((c: string) => (
            <option key={c} value={c}>{titleCase(c)}</option>
          ))}
        </select>
        <select className="input !w-40" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">All statuses</option>
          {["uploaded", "processing", "processed", "failed"].map((s) => (
            <option key={s} value={s}>{titleCase(s)}</option>
          ))}
        </select>
        {(q || category || status) && (
          <button
            className="btn-ghost !px-3 text-xs"
            onClick={() => { setQ(""); setCategory(""); setStatus(""); }}
          >
            <Filter className="h-3.5 w-3.5" /> Clear
          </button>
        )}
      </div>

      {/* Table */}
      {isLoading ? (
        <PageLoader />
      ) : filtered.length === 0 ? (
        <div className="card">
          <EmptyState
            icon={<FileText className="h-10 w-10" />}
            title="No documents found"
            subtitle="Upload documents or create one to start building your knowledge base."
            action={
              <button className="btn-primary" onClick={() => setUploadOpen(true)}>
                <CloudUpload className="h-4 w-4" /> Upload your first document
              </button>
            }
          />
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="border-b border-base-700/60 bg-base-800/40">
                <th className="table-head">Document</th>
                <th className="table-head hidden md:table-cell">Category</th>
                <th className="table-head">Status</th>
                <th className="table-head hidden lg:table-cell">Entities</th>
                <th className="table-head hidden lg:table-cell">Chunks</th>
                <th className="table-head hidden md:table-cell">Size</th>
                <th className="table-head hidden lg:table-cell">Created</th>
                <th className="table-head text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((doc) => (
                <tr
                  key={doc.id}
                  className="cursor-pointer border-b border-base-700/30 transition-colors hover:bg-base-800/50"
                  onClick={() => navigate(`/documents/${doc.id}`)}
                >
                  <td className="table-cell">
                    <div className="flex items-center gap-3">
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand-light">
                        <FileText className="h-4 w-4" />
                      </div>
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-200">{doc.title}</p>
                        <p className="text-xs text-slate-500">
                          {doc.doc_type.toUpperCase()} · v{doc.version}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td className="table-cell hidden md:table-cell">
                    <Badge tone="brand">{titleCase(doc.category)}</Badge>
                  </td>
                  <td className="table-cell">
                    <span className={`badge border ${STATUS_STYLES[doc.status] ?? STATUS_STYLES.uploaded}`}>
                      {doc.status}
                    </span>
                  </td>
                  <td className="table-cell hidden text-slate-400 lg:table-cell">{doc.entity_count}</td>
                  <td className="table-cell hidden text-slate-400 lg:table-cell">{doc.chunk_count}</td>
                  <td className="table-cell hidden text-slate-400 md:table-cell">{formatBytes(doc.file_size)}</td>
                  <td className="table-cell hidden text-slate-400 lg:table-cell">{formatDate(doc.created_at)}</td>
                  <td className="table-cell text-right" onClick={(e) => e.stopPropagation()}>
                    <div className="flex justify-end gap-1">
                      <button
                        className="rounded-lg p-2 text-slate-500 hover:bg-base-700 hover:text-cyan-400"
                        title="Reprocess"
                        onClick={() => {
                          reprocess.mutate(doc.id);
                          toast("info", "Reprocessing started");
                        }}
                      >
                        <RefreshCw className="h-4 w-4" />
                      </button>
                      <button
                        className="rounded-lg p-2 text-slate-500 hover:bg-red-500/10 hover:text-accent-red"
                        title="Delete"
                        onClick={() => setDeleteTarget(doc)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {data && data.pages > 1 && (
            <div className="flex items-center justify-between border-t border-base-700/60 px-4 py-3">
              <p className="text-xs text-slate-500">
                Page {data.page} of {data.pages} · {data.total} documents
              </p>
              <div className="flex gap-2">
                <button className="btn-secondary !px-3 !py-1.5 text-xs" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                  Previous
                </button>
                <button className="btn-secondary !px-3 !py-1.5 text-xs" disabled={page >= data.pages} onClick={() => setPage(page + 1)}>
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      <UploadModal open={uploadOpen} onClose={() => setUploadOpen(false)} />
      <CreateModal open={createOpen} onClose={() => setCreateOpen(false)} />
      <ConfirmDialog
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete document"
        message={`Delete "${deleteTarget?.title}"? It will be removed from search and the knowledge graph.`}
        danger
        confirmLabel="Delete"
        onConfirm={() => {
          if (deleteTarget) {
            deleteDoc.mutate(deleteTarget.id);
            toast("success", "Document deleted");
          }
        }}
      />
    </div>
  );
}

function UploadModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const upload = useUploadDocument();
  const [files, setFiles] = useState<File[]>([]);
  const [category, setCategory] = useState("general");
  const [description, setDescription] = useState("");

  const submit = async () => {
    for (const file of files) {
      const form = new FormData();
      form.append("file", file);
      form.append("category", category);
      form.append("description", description);
      await upload.mutateAsync(form);
    }
    toast("success", `Uploaded ${files.length} document(s) — processing in background`);
    setFiles([]);
    onClose();
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Upload documents"
      footer={
        <>
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" disabled={!files.length || upload.isPending} onClick={submit}>
            <CloudUpload className="h-4 w-4" /> Upload & process
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <label className="block cursor-pointer rounded-xl border-2 border-dashed border-base-600 bg-base-800/40 p-8 text-center transition-colors hover:border-brand/50">
          <CloudUpload className="mx-auto mb-2 h-8 w-8 text-brand-light" />
          <p className="text-sm font-medium text-slate-300">Drop files or click to browse</p>
          <p className="mt-1 text-xs text-slate-500">PDF · DOCX · PPTX · XLSX · CSV · MD · TXT · EML</p>
          <input
            type="file"
            multiple
            className="hidden"
            accept=".pdf,.docx,.pptx,.xlsx,.xls,.csv,.md,.txt,.text,.eml"
            onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
          />
        </label>
        {files.length > 0 && (
          <div className="space-y-1.5">
            {files.map((f, i) => (
              <div key={i} className="flex items-center justify-between rounded-lg bg-base-800/60 px-3 py-2 text-sm">
                <span className="truncate text-slate-300">{f.name}</span>
                <span className="ml-2 shrink-0 text-xs text-slate-500">{formatBytes(f.size)}</span>
              </div>
            ))}
          </div>
        )}
        <div>
          <label className="label">Category</label>
          <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
            {["general", "policy", "hr", "project", "research", "engineering", "marketing", "finance", "product", "security", "legal"].map((c) => (
              <option key={c} value={c}>{titleCase(c)}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">Description</label>
          <textarea className="input" rows={2} value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        {upload.isPending && <ProgressBar value={60} />}
      </div>
    </Modal>
  );
}

function CreateModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const create = useCreateDocument();
  const [form, setForm] = useState({ title: "", content: "", category: "general", description: "" });

  const submit = async () => {
    if (!form.title.trim()) return toast("error", "Title is required");
    await create.mutateAsync(form);
    toast("success", "Document created — processing in background");
    setForm({ title: "", content: "", category: "general", description: "" });
    onClose();
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Create document"
      width="max-w-xl"
      footer={
        <>
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" disabled={create.isPending} onClick={submit}>Create</button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label className="label">Title</label>
          <input className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="label">Category</label>
            <select className="input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {["general", "policy", "hr", "project", "research", "engineering", "marketing", "finance", "product", "security", "legal"].map((c) => (
                <option key={c} value={c}>{titleCase(c)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Description</label>
            <input className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
        </div>
        <div>
          <label className="label">Content</label>
          <textarea className="input font-mono !text-xs" rows={10} value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} placeholder="Paste document content here…" />
        </div>
      </div>
    </Modal>
  );
}
