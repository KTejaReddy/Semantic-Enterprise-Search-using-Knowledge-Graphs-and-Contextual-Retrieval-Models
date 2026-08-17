import { motion } from "framer-motion";
import {
  BarChart3, Bot, Brain, Cpu, FileBarChart, FileText, FlaskConical, History,
  LayoutDashboard, Plug, Search, Settings, Share2, Shield, Sparkles,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { navForRole, useAuthStore } from "@/store/auth";
import { initials } from "@/lib/utils";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  "layout-dashboard": LayoutDashboard,
  "file-text": FileText,
  "share-2": Share2,
  search: Search,
  sparkles: Sparkles,
  plug: Plug,
  bot: Bot,
  cpu: Cpu,
  "flask-conical": FlaskConical,
  "bar-chart-3": BarChart3,
  "file-bar-chart": FileBarChart,
  history: History,
  shield: Shield,
  settings: Settings,
  brain: Brain,
};

export function Sidebar() {
  const user = useAuthStore((s) => s.user);
  const items = navForRole(user?.role?.code ?? "");

  return (
    <aside className="flex h-full w-60 flex-col border-r border-base-700/60 bg-base-900/80 backdrop-blur">
      <div className="flex items-center gap-2.5 px-5 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand to-accent-cyan shadow-glow">
          <Share2 className="h-5 w-5 text-white" />
        </div>
        <div>
          <p className="text-sm font-bold tracking-tight text-slate-100">Knowledge AI</p>
          <p className="text-[10px] font-medium uppercase tracking-widest text-brand-light">Enterprise Search</p>
        </div>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-2">
        {items.map((item) => {
          const Icon = ICONS[item.icon] ?? FileText;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? "bg-brand/15 text-brand-light shadow-glow-sm"
                    : "text-slate-400 hover:bg-base-800 hover:text-slate-200"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon className={`h-[18px] w-[18px] transition-colors ${isActive ? "text-brand-light" : "text-slate-500 group-hover:text-slate-300"}`} />
                  <span>{item.label}</span>
                  {isActive && (
                    <motion.span layoutId="nav-pill" className="ml-auto h-1.5 w-1.5 rounded-full bg-brand-light" />
                  )}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-base-700/60 p-4">
        {user && (
          <div className="flex items-center gap-3">
            <div
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white"
              style={{ background: user.avatar_color || "#6366f1" }}
            >
              {initials(user.full_name)}
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-200">{user.full_name}</p>
              <p className="truncate text-[11px] text-slate-500">{user.role?.name ?? user.role_code}</p>
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}
