export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit",
  });
}

export function formatBytes(bytes: number): string {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.min(units.length - 1, Math.floor(Math.log(bytes) / Math.log(1024)));
  return `${(bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "—";
  const seconds = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 30) return `${days}d ago`;
  return formatDate(iso);
}

export function initials(name: string): string {
  return name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export const ENTITY_COLORS: Record<string, string> = {
  person: "#818cf8",
  org: "#f472b6",
  department: "#fb923c",
  project: "#34d399",
  policy: "#f87171",
  location: "#38bdf8",
  product: "#fbbf24",
  event: "#c084fc",
  technology: "#2dd4bf",
  topic: "#94a3b8",
};

export const STATUS_STYLES: Record<string, string> = {
  processed: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  processing: "bg-cyan-500/10 text-cyan-400 border-cyan-500/30",
  uploaded: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  failed: "bg-red-500/10 text-red-400 border-red-500/30",
};

export const TYPE_ICONS: Record<string, string> = {
  pdf: "file-text", docx: "file-text", pptx: "presentation", xlsx: "table",
  csv: "table", md: "file-text", txt: "file-text", email: "mail",
  image: "image", text: "file-text",
};
