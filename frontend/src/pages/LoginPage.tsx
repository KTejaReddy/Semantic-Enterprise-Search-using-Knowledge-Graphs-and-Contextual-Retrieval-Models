import { motion } from "framer-motion";
import { BrainCircuit, KeyRound, LogIn, Share2, UserPlus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useLogin, useRegister } from "@/lib/queries";
import { useAuthStore } from "@/store/auth";
import { toast } from "@/components/ui";

export function LoginPage() {
  const navigate = useNavigate();
  const setUser = useAuthStore((s) => s.setUser);
  const login = useLogin();
  const register = useRegister();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [form, setForm] = useState({
    email: "",
    password: "",
    full_name: "",
    role_code: "analyst",
    department: "",
  });

  const DEMO_ACCOUNTS = [
    { label: "Admin", email: "admin@enterprise.com", password: "Admin@12345" },
    { label: "Knowledge Manager", email: "knowledge.manager@enterprise.com", password: "Demo@12345" },
    { label: "Analyst", email: "analyst@enterprise.com", password: "Demo@12345" },
    { label: "AI Engineer", email: "ai.engineer@enterprise.com", password: "Demo@12345" },
  ];

  const fillDemo = (email: string, password: string) => {
    setMode("login");
    setForm((f) => ({ ...f, email, password }));
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const data =
        mode === "login"
          ? await login.mutateAsync({ email: form.email, password: form.password })
          : await register.mutateAsync(form);
      setUser(data.user);
      toast("success", `Welcome, ${data.user.full_name}!`);
      navigate("/");
    } catch (err: any) {
      toast("error", err?.response?.data?.detail || "Authentication failed");
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute left-1/4 top-1/4 h-72 w-72 rounded-full bg-brand/20 blur-[120px]" />
        <div className="absolute bottom-1/4 right-1/4 h-72 w-72 rounded-full bg-accent-cyan/10 blur-[120px]" />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="relative w-full max-w-md"
      >
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-brand to-accent-cyan shadow-glow">
            <Share2 className="h-7 w-7 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-slate-100">Knowledge Intelligence Platform</h1>
          <p className="mt-1.5 max-w-sm text-sm text-slate-500">
            Semantic Enterprise Search — Knowledge Graphs & Contextual Retrieval Models
          </p>
        </div>

        <div className="card p-7">
          <div className="mb-6 flex rounded-lg bg-base-800 p-1">
            {(["login", "register"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex-1 rounded-md px-4 py-2 text-sm font-medium transition-all ${
                  mode === m ? "bg-brand text-white shadow-glow-sm" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {m === "login" ? "Sign in" : "Create account"}
              </button>
            ))}
          </div>

          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label">Email</label>
              <input
                type="email"
                required
                className="input"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Password</label>
              <input
                type="password"
                required
                minLength={mode === "register" ? 8 : 6}
                className="input"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
            </div>
            {mode === "register" && (
              <>
                <div>
                  <label className="label">Full name</label>
                  <input
                    className="input"
                    value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  />
                </div>
                <div>
                  <label className="label">Role</label>
                  <select
                    className="input"
                    value={form.role_code}
                    onChange={(e) => setForm({ ...form, role_code: e.target.value })}
                  >
                    <option value="analyst">Research Analyst</option>
                    <option value="knowledge_manager">Knowledge Manager</option>
                    <option value="ai_engineer">AI Engineer</option>
                  </select>
                </div>
              </>
            )}
            <button
              type="submit"
              disabled={login.isPending || register.isPending}
              className="btn-primary w-full !py-2.5"
            >
              {mode === "login" ? <LogIn className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
              {login.isPending || register.isPending
                ? "Please wait…"
                : mode === "login"
                  ? "Sign in to platform"
                  : "Create account"}
            </button>
          </form>

          <div className="mt-6 rounded-lg border border-brand/20 bg-brand/5 p-3.5">
            <p className="flex items-center gap-2 text-xs font-semibold text-brand-light">
              <BrainCircuit className="h-3.5 w-3.5" /> Demo credentials
            </p>
            <div className="mt-2 grid gap-1">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.label}
                  type="button"
                  onClick={() => fillDemo(acc.email, acc.password)}
                  className="flex items-start gap-1.5 rounded px-1 py-0.5 text-left text-[11px] text-slate-400 transition-colors hover:bg-brand/10 hover:text-brand-light"
                  title={`Fill in ${acc.label} credentials`}
                >
                  <KeyRound className="mt-0.5 h-3 w-3 shrink-0" />
                  <span>
                    <span className="font-semibold text-slate-300">{acc.label}</span> — {acc.email} / {acc.password}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>

        <p className="mt-6 text-center text-xs text-slate-600">
          Enterprise-grade semantic search · Knowledge graphs · Hybrid retrieval · BYOK AI
        </p>
      </motion.div>
    </div>
  );
}
