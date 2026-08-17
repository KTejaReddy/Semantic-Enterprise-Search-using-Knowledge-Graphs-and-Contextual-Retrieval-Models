import { KeyRound, Save, Settings2, Shield, SlidersHorizontal } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { useSettings, useUpdateSettings } from "@/lib/queries";
import { useAuthStore } from "@/store/auth";
import { Badge, PageLoader, Spinner, toast } from "@/components/ui";
import { initials } from "@/lib/utils";

export function SettingsPage() {
  const user = useAuthStore((s) => s.user);
  const { data: settings, isLoading } = useSettings();
  const updateSettings = useUpdateSettings();
  const [tab, setTab] = useState<"profile" | "platform" | "security">("profile");
  const [saving, setSaving] = useState(false);

  if (isLoading) return <PageLoader />;

  const saveAll = async (edits: Record<string, string>) => {
    setSaving(true);
    try {
      await updateSettings.mutateAsync(edits);
      toast("success", "Settings saved");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Settings</h1>
        <p className="mt-1 text-sm text-slate-500">Profile, platform configuration and security preferences.</p>
      </div>

      <div className="flex gap-1 rounded-xl bg-base-800/60 p-1">
        {([
          ["profile", "Profile", KeyRound],
          ["platform", "Platform", SlidersHorizontal],
          ["security", "Security", Shield],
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

      {tab === "profile" && user && <ProfileTab user={user} />}
      {tab === "platform" && (
        <PlatformTab settings={settings ?? {}} onSave={saveAll} saving={saving} />
      )}
      {tab === "security" && <SecurityTab onSave={saveAll} saving={saving} />}
    </div>
  );
}

function ProfileTab({ user }: { user: any }) {
  const [form, setForm] = useState({
    full_name: user.full_name,
    department: user.department,
    title: user.title,
  });
  const [saving, setSaving] = useState(false);

  const save = async () => {
    setSaving(true);
    try {
      await api.patch(`/users/${user.id}`, form);
      toast("success", "Profile updated");
    } catch (e: any) {
      toast("error", e?.response?.data?.detail || "Failed to update");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card p-6">
      <div className="mb-6 flex items-center gap-4">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl text-xl font-bold text-white" style={{ background: user.avatar_color || "#6366f1" }}>
          {initials(user.full_name)}
        </div>
        <div>
          <p className="text-lg font-bold text-slate-100">{user.full_name}</p>
          <p className="text-sm text-slate-500">{user.email}</p>
          <div className="mt-1.5">
            <Badge tone={user.role?.code === "admin" ? "red" : "brand"}>{user.role?.name}</Badge>
          </div>
        </div>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <div><label className="label">Full name</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
        <div><label className="label">Title</label><input className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
        <div><label className="label">Department</label><input className="input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} /></div>
        <div className="flex items-end"><label className="label">Member since</label></div>
      </div>
      <div className="mt-6">
        <button className="btn-primary" onClick={save} disabled={saving}>
          {saving ? <Spinner className="h-4 w-4" /> : <Save className="h-4 w-4" />} Save profile
        </button>
      </div>
    </div>
  );
}

function PlatformTab({ settings, onSave, saving }: { settings: Record<string, any[]>; onSave: (e: Record<string, string>) => Promise<void>; saving: boolean }) {
  const [edits, setEdits] = useState<Record<string, string>>({});

  const set = (key: string, value: string) => setEdits((e) => ({ ...e, [key]: value }));

  const categories = Object.entries(settings);

  return (
    <div className="space-y-5">
      {categories.map(([category, items]) => (
        <div key={category} className="card p-6">
          <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Settings2 className="h-4 w-4 text-brand-light" /> {category}
          </h2>
          <div className="space-y-4">
            {(items as any[]).map((s) => (
              <div key={s.key}>
                <label className="label">{s.key}</label>
                {s.key.includes("enabled") || s.key.includes("expansion") || s.key.includes("citations") || s.key.includes("mfa") ? (
                  <select className="input" value={edits[s.key] ?? s.value} onChange={(e) => set(s.key, e.target.value)}>
                    <option value="true">Enabled</option>
                    <option value="false">Disabled</option>
                  </select>
                ) : (
                  <input className="input font-mono !text-xs" value={edits[s.key] ?? s.value} onChange={(e) => set(s.key, e.target.value)} />
                )}
                {s.description && <p className="mt-1 text-xs text-slate-600">{s.description}</p>}
              </div>
            ))}
          </div>
        </div>
      ))}
      <div className="flex justify-end">
        <button className="btn-primary" onClick={() => onSave(edits)} disabled={saving || !Object.keys(edits).length}>
          {saving ? <Spinner className="h-4 w-4" /> : <Save className="h-4 w-4" />} Save settings
        </button>
      </div>
    </div>
  );
}

function SecurityTab({ onSave, saving }: { onSave: (e: Record<string, string>) => Promise<void>; saving: boolean }) {
  const [passwords, setPasswords] = useState({ current: "", new: "", confirm: "" });

  const changePassword = async () => {
    if (passwords.new !== passwords.confirm) return toast("error", "Passwords do not match");
    if (passwords.new.length < 8) return toast("error", "New password must be at least 8 characters");
    try {
      await api.post("/auth/change-password", {
        current_password: passwords.current,
        new_password: passwords.new,
      });
      toast("success", "Password changed");
      setPasswords({ current: "", new: "", confirm: "" });
    } catch (e: any) {
      toast("error", e?.response?.data?.detail || "Failed to change password");
    }
  };

  return (
    <div className="space-y-5">
      <div className="card p-6">
        <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-200">
          <KeyRound className="h-4 w-4 text-accent-amber" /> Change password
        </h2>
        <div className="space-y-4">
          <div><label className="label">Current password</label><input type="password" className="input" value={passwords.current} onChange={(e) => setPasswords({ ...passwords, current: e.target.value })} /></div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div><label className="label">New password</label><input type="password" className="input" value={passwords.new} onChange={(e) => setPasswords({ ...passwords, new: e.target.value })} /></div>
            <div><label className="label">Confirm new password</label><input type="password" className="input" value={passwords.confirm} onChange={(e) => setPasswords({ ...passwords, confirm: e.target.value })} /></div>
          </div>
          <button className="btn-primary" onClick={changePassword} disabled={saving}>
            {saving ? <Spinner className="h-4 w-4" /> : <Shield className="h-4 w-4" />} Update password
          </button>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="mb-4 text-sm font-semibold text-slate-200">Security status</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          {[
            ["JWT sessions", "Active", "emerald"],
            ["API key encryption", "Fernet at rest", "emerald"],
            ["Rate limiting", "Enabled", "cyan"],
            ["Audit logging", "Enabled", "emerald"],
            ["RBAC", "4 roles", "brand"],
            ["Registration", "Open", "amber"],
          ].map(([k, v, tone]: any[]) => (
            <div key={k} className="rounded-lg bg-base-800/40 p-3.5">
              <p className="text-xs text-slate-500">{k}</p>
              <div className="mt-1"><Badge tone={tone}>{v}</Badge></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
