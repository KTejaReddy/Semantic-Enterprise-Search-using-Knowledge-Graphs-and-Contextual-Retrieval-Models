import { Clock, FilePlus2, GitCommit, History, Package } from "lucide-react";
import { useTimeline } from "@/lib/queries";
import { EmptyState, PageLoader } from "@/components/ui";
import { formatDateTime, titleCase } from "@/lib/utils";

const EVENT_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  document: FilePlus2,
  version: GitCommit,
  milestone: Package,
  change: History,
};

export function TimelinePage() {
  const { data, isLoading } = useTimeline();

  if (isLoading) return <PageLoader />;

  return (
    <div className="mx-auto max-w-3xl space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Knowledge Timeline</h1>
        <p className="mt-1 text-sm text-slate-500">
          Every document ingestion, version change and knowledge event across the platform.
        </p>
      </div>

      {!data?.length ? (
        <div className="card">
          <EmptyState
            icon={<Clock className="h-10 w-10" />}
            title="No timeline events yet"
            subtitle="Document ingestion and knowledge changes will appear here."
          />
        </div>
      ) : (
        <div className="relative space-y-0 pl-8">
          <div className="absolute bottom-0 left-[11px] top-2 w-px bg-gradient-to-b from-brand via-base-600 to-transparent" />
          {data.map((e: any) => {
            const Icon = EVENT_ICONS[e.event_type] ?? Package;
            return (
              <div key={e.id} className="relative pb-8">
                <div className="absolute -left-8 top-0 flex h-6 w-6 items-center justify-center rounded-full border border-base-600 bg-base-850">
                  <Icon className="h-3 w-3 text-brand-light" />
                </div>
                <div className="card p-4 transition-all hover:border-brand/30">
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm font-semibold text-slate-200">{e.title}</p>
                    <span className="shrink-0 text-[11px] text-slate-500">{formatDateTime(e.occurred_at)}</span>
                  </div>
                  {e.description && <p className="mt-1 text-xs text-slate-500">{e.description}</p>}
                  <p className="mt-2 text-[10px] font-semibold uppercase tracking-wider text-slate-600">
                    {titleCase(e.event_type)} · {e.entity_name}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
