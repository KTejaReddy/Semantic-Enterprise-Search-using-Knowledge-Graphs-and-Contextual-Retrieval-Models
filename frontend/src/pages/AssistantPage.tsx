import { AnimatePresence, motion } from "framer-motion";
import {
  BookOpen, Bot, ChevronDown, Cpu, GitBranch, Link2, Send, Sparkles, User,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAsk, useProviders } from "@/lib/queries";
import { Badge, toast } from "@/components/ui";
import { ENTITY_COLORS, titleCase } from "@/lib/utils";

interface ChatMsg {
  role: "user" | "assistant";
  content: string;
  meta?: {
    provider: string;
    model: string;
    confidence: number;
    latency_ms: number;
    citations: { document_id: number; title: string; snippet: string; score: number }[];
    related_entities: { entity_id: number; name: string; entity_type: string }[];
    graph_paths: { path: { entity_id: number; name: string; type: string }[] }[];
    reasoning?: string;
  };
}

const SUGGESTIONS = [
  "What projects involve AI?",
  "Who worked with James Rodriguez on Project Atlas?",
  "Find cybersecurity policies.",
  "Summarize the data privacy guidelines.",
  "What changed in version 3 of the HR policy?",
];

export function AssistantPage() {
  const navigate = useNavigate();
  const ask = useAsk();
  const { data: providers } = useProviders();
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: "assistant",
      content:
        "Hello! I'm your Knowledge Intelligence Assistant. I answer questions grounded in your enterprise documents — with citations, related entities, and knowledge-graph paths. Ask me anything about your organization's knowledge base.",
    },
  ]);
  const [input, setInput] = useState("");
  const [providerId, setProviderId] = useState<number | undefined>();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async (text?: string) => {
    const q = (text ?? input).trim();
    if (!q || ask.isPending) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", content: q }]);
    try {
      const res = await ask.mutateAsync({
        question: q,
        mode: "hybrid",
        top_k: 6,
        use_rag: true,
        provider_id: providerId,
      });
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: res.answer,
          meta: {
            provider: res.provider,
            model: res.model,
            confidence: res.confidence,
            latency_ms: res.latency_ms,
            citations: res.citations,
            related_entities: res.related_entities,
            graph_paths: res.graph_paths,
            reasoning: res.reasoning,
          },
        },
      ]);
    } catch (e: any) {
      toast("error", e?.response?.data?.detail || "Assistant request failed");
      setMessages((m) => [
        ...m,
        { role: "assistant", content: "I hit an error while answering. Please try again." },
      ]);
    }
  };

  return (
    <div className="flex h-[calc(100vh-7rem)] flex-col animate-fade-in">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">AI Assistant</h1>
          <p className="mt-1 text-sm text-slate-500">
            Retrieval-augmented answers with citations, entities & graph paths
          </p>
        </div>
        {providers?.length ? (
          <select
            className="input !w-64 !py-2"
            value={providerId ?? ""}
            onChange={(e) => setProviderId(e.target.value ? Number(e.target.value) : undefined)}
          >
            <option value="">Auto (default provider)</option>
            {providers.map((p) => (
              <option key={p.id} value={p.id}>{p.name} — {p.provider_type}</option>
            ))}
          </select>
        ) : (
          <Badge tone="amber">No AI provider configured — extractive mode</Badge>
        )}
      </div>

      <div className="card flex min-h-0 flex-1 flex-col overflow-hidden">
        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {messages.map((m, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex gap-3 ${m.role === "user" ? "justify-end" : ""}`}
            >
              {m.role === "assistant" && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand to-accent-cyan">
                  <Bot className="h-4 w-4 text-white" />
                </div>
              )}
              <div className={`max-w-[80%] ${m.role === "user" ? "order-first" : ""}`}>
                <div
                  className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    m.role === "user"
                      ? "rounded-br-sm bg-brand text-white shadow-glow-sm"
                      : "rounded-bl-sm border border-base-700 bg-base-800/70 text-slate-200"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{m.content}</div>

                  {m.meta && (
                    <div className="mt-3 space-y-3 border-t border-base-700/60 pt-3">
                      {/* Citations */}
                      {m.meta.citations.length > 0 && (
                        <div>
                          <p className="mb-1.5 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-accent-cyan">
                            <BookOpen className="h-3 w-3" /> Citations ({m.meta.citations.length})
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {m.meta.citations.map((c) => (
                              <button
                                key={c.document_id}
                                onClick={() => navigate(`/documents/${c.document_id}`)}
                                className="rounded-md border border-base-600 bg-base-850 px-2 py-1 text-[11px] text-slate-300 transition-colors hover:border-brand/50 hover:text-brand-light"
                                title={c.snippet}
                              >
                                [n] {c.title.slice(0, 40)}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Related entities */}
                      {m.meta.related_entities.length > 0 && (
                        <div>
                          <p className="mb-1.5 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-accent-pink">
                            <Link2 className="h-3 w-3" /> Related entities
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {m.meta.related_entities.slice(0, 8).map((e) => (
                              <span key={e.entity_id} className="chip border-base-600 text-xs text-slate-300">
                                <span className="h-1.5 w-1.5 rounded-full" style={{ background: ENTITY_COLORS[e.entity_type] ?? "#94a3b8" }} />
                                {e.name}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Graph paths */}
                      {m.meta.graph_paths.length > 0 && (
                        <div>
                          <p className="mb-1.5 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-accent-emerald">
                            <GitBranch className="h-3 w-3" /> Knowledge graph paths
                          </p>
                          {m.meta.graph_paths.slice(0, 3).map((p, pi) => (
                            <div key={pi} className="mb-1 flex flex-wrap items-center gap-1 text-xs text-slate-400">
                              {p.path.map((node, ni) => (
                                <span key={ni} className="flex items-center gap-1">
                                  <span className="chip border-brand/30 bg-brand/5 text-brand-light">{node.name}</span>
                                  {ni < p.path.length - 1 && <span className="text-slate-600">→</span>}
                                </span>
                              ))}
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Meta footer */}
                      <div className="flex flex-wrap items-center gap-2 pt-1 text-[10px] text-slate-500">
                        <span className="flex items-center gap-1"><Cpu className="h-3 w-3" /> {titleCase(m.meta.provider)} · {m.meta.model}</span>
                        <span className="flex items-center gap-1"><Sparkles className="h-3 w-3" /> {Math.round(m.meta.confidence * 100)}% confidence</span>
                        <span>{m.meta.latency_ms}ms</span>
                        {m.meta.reasoning && (
                          <button className="flex items-center gap-1 text-slate-600 hover:text-slate-400">
                            <ChevronDown className="h-3 w-3" /> {m.meta.reasoning.slice(0, 60)}…
                          </button>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </div>
              {m.role === "user" && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-base-700">
                  <User className="h-4 w-4 text-slate-300" />
                </div>
              )}
            </motion.div>
          ))}
          {ask.isPending && (
            <div className="flex gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand to-accent-cyan">
                <Bot className="h-4 w-4 text-white" />
              </div>
              <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-sm border border-base-700 bg-base-800/70 px-4 py-3">
                {[0, 1, 2].map((i) => (
                  <motion.span
                    key={i}
                    className="h-1.5 w-1.5 rounded-full bg-brand-light"
                    animate={{ opacity: [0.3, 1, 0.3] }}
                    transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }}
                  />
                ))}
                <span className="ml-2 text-xs text-slate-500">Retrieving & reasoning…</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Suggestions */}
        <div className="border-t border-base-700/60 px-4 pt-3">
          <div className="flex flex-wrap gap-1.5 pb-1">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => send(s)}
                className="chip border-base-600 text-xs text-slate-400 transition-all hover:border-brand/50 hover:text-brand-light"
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        {/* Input */}
        <div className="border-t border-base-700/60 p-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
            className="flex items-end gap-3"
          >
            <textarea
              className="input min-h-11 max-h-32 flex-1 resize-none"
              rows={1}
              placeholder="Ask a question about your enterprise knowledge…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
            />
            <button type="submit" className="btn-primary !p-3" disabled={ask.isPending || !input.trim()}>
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
