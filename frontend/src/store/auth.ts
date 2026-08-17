import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  setUser: (user: User | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      setUser: (user) => set({ user }),
      logout: () => {
        localStorage.removeItem("ses_access");
        localStorage.removeItem("ses_refresh");
        set({ user: null });
      },
    }),
    { name: "ses_user" }
  )
);

export interface NavItem {
  to: string;
  label: string;
  icon: string;
  roles: string[];
}

// Role-based navigation (different sidebar per role)
export const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Dashboard", icon: "layout-dashboard", roles: ["admin", "knowledge_manager", "analyst", "ai_engineer"] },
  { to: "/documents", label: "Documents", icon: "file-text", roles: ["admin", "knowledge_manager", "analyst", "ai_engineer"] },
  { to: "/graph", label: "Knowledge Graph", icon: "share-2", roles: ["admin", "knowledge_manager", "analyst", "ai_engineer"] },
  { to: "/search", label: "Semantic Search", icon: "search", roles: ["admin", "knowledge_manager", "analyst", "ai_engineer"] },
  { to: "/assistant", label: "AI Assistant", icon: "sparkles", roles: ["admin", "knowledge_manager", "analyst", "ai_engineer"] },
  { to: "/providers", label: "AI Providers", icon: "plug", roles: ["admin", "ai_engineer"] },
  { to: "/prompts", label: "Prompt Studio", icon: "bot", roles: ["admin", "ai_engineer"] },
  { to: "/models", label: "Model Manager", icon: "cpu", roles: ["admin", "ai_engineer"] },
  { to: "/lab", label: "KG Lab", icon: "flask-conical", roles: ["admin", "knowledge_manager", "ai_engineer"] },
  { to: "/analytics", label: "Analytics", icon: "bar-chart-3", roles: ["admin", "knowledge_manager", "analyst"] },
  { to: "/reports", label: "Reports", icon: "file-bar-chart", roles: ["admin", "knowledge_manager", "analyst"] },
  { to: "/timeline", label: "Knowledge Timeline", icon: "history", roles: ["admin", "knowledge_manager", "analyst", "ai_engineer"] },
  { to: "/admin", label: "Admin", icon: "shield", roles: ["admin"] },
  { to: "/settings", label: "Settings", icon: "settings", roles: ["admin", "knowledge_manager", "ai_engineer"] },
];

export function navForRole(roleCode?: string): NavItem[] {
  return NAV_ITEMS.filter((n) => n.roles.includes(roleCode ?? ""));
}

export function hasPermission(user: User | null, code: string): boolean {
  if (!user) return false;
  if (user.role?.code === "admin") return true;
  return user.role?.permissions?.includes(code) ?? false;
}
