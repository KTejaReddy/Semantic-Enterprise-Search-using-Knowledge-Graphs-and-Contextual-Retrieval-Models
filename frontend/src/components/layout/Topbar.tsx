import { AnimatePresence, motion } from "framer-motion";
import { Bell, ChevronDown, LogOut, Search, User as UserIcon } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMarkRead, useNotifications, useUnreadCount } from "@/lib/queries";
import { useAuthStore } from "@/store/auth";
import { timeAgo } from "@/lib/utils";

export function Topbar({ onGlobalSearch }: { onGlobalSearch?: (q: string) => void }) {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const { data: unread } = useUnreadCount();
  const { data: notifications } = useNotifications();
  const markRead = useMarkRead();
  const [notifOpen, setNotifOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [query, setQuery] = useState("");
  const notifRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) setNotifOpen(false);
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      navigate(`/search?q=${encodeURIComponent(query.trim())}`);
      setQuery("");
      onGlobalSearch?.(query.trim());
    }
  };

  return (
    <header className="flex h-16 shrink-0 items-center gap-4 border-b border-base-700/60 bg-base-900/60 px-6 backdrop-blur">
      <form onSubmit={handleSearch} className="relative w-full max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search the knowledge base…"
          className="input !py-2 !pl-10"
        />
        <kbd className="absolute right-3 top-1/2 hidden -translate-y-1/2 rounded border border-base-600 bg-base-800 px-1.5 py-0.5 text-[10px] text-slate-500 md:block">
          ↵
        </kbd>
      </form>

      <div className="ml-auto flex items-center gap-2">
        {/* Notifications */}
        <div className="relative" ref={notifRef}>
          <button
            onClick={() => setNotifOpen((v) => !v)}
            className="relative rounded-lg p-2.5 text-slate-400 transition-colors hover:bg-base-800 hover:text-slate-200"
          >
            <Bell className="h-5 w-5" />
            {!!unread?.count && (
              <span className="absolute right-1.5 top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-accent-red px-1 text-[10px] font-bold text-white">
                {unread.count > 9 ? "9+" : unread.count}
              </span>
            )}
          </button>
          <AnimatePresence>
            {notifOpen && (
              <motion.div
                initial={{ opacity: 0, y: 8, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: 8, scale: 0.98 }}
                className="absolute right-0 z-50 mt-2 w-80 card p-2"
              >
                <div className="flex items-center justify-between px-3 py-2">
                  <p className="text-sm font-semibold text-slate-200">Notifications</p>
                  <button
                    className="text-xs text-brand-light hover:underline"
                    onClick={() => markRead.mutate({ all: true })}
                  >
                    Mark all read
                  </button>
                </div>
                <div className="max-h-80 overflow-y-auto">
                  {(notifications ?? []).slice(0, 12).map((n) => (
                    <button
                      key={n.id}
                      onClick={() => {
                        markRead.mutate({ ids: [n.id] });
                        if (n.link) navigate(n.link);
                        setNotifOpen(false);
                      }}
                      className={`w-full rounded-lg px-3 py-2.5 text-left transition-colors hover:bg-base-800 ${
                        n.is_read ? "opacity-60" : ""
                      }`}
                    >
                      <p className="text-sm font-medium text-slate-200">{n.title}</p>
                      {n.message && <p className="mt-0.5 line-clamp-2 text-xs text-slate-500">{n.message}</p>}
                      <p className="mt-1 text-[10px] text-slate-600">{timeAgo(n.created_at)}</p>
                    </button>
                  ))}
                  {!notifications?.length && (
                    <p className="px-3 py-6 text-center text-sm text-slate-500">No notifications yet</p>
                  )}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* User menu */}
        <div className="relative" ref={menuRef}>
          <button
            onClick={() => setMenuOpen((v) => !v)}
            className="flex items-center gap-2.5 rounded-lg p-1.5 transition-colors hover:bg-base-800"
          >
            <div
              className="flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold text-white"
              style={{ background: user?.avatar_color || "#6366f1" }}
            >
              {(user?.full_name ?? "?")
                .split(" ")
                .map((p) => p[0])
                .slice(0, 2)
                .join("")
                .toUpperCase()}
            </div>
            <ChevronDown className="h-4 w-4 text-slate-500" />
          </button>
          <AnimatePresence>
            {menuOpen && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 8 }}
                className="absolute right-0 z-50 mt-2 w-64 card p-2"
              >
                <div className="border-b border-base-700/60 px-3 py-2.5">
                  <p className="text-sm font-semibold text-slate-200">{user?.full_name}</p>
                  <p className="text-xs text-slate-500">{user?.email}</p>
                </div>
                <div className="py-1.5">
                  <button
                    onClick={() => {
                      setMenuOpen(false);
                      navigate("/settings");
                    }}
                    className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-slate-300 hover:bg-base-800"
                  >
                    <UserIcon className="h-4 w-4 text-slate-500" /> Profile & Settings
                  </button>
                  <button
                    onClick={() => {
                      logout();
                      navigate("/login");
                    }}
                    className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-accent-red hover:bg-red-500/10"
                  >
                    <LogOut className="h-4 w-4" /> Sign out
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </header>
  );
}
