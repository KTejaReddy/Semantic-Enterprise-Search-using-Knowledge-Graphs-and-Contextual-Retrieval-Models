import { useCallback, useMemo, useState } from "react";
import ReactFlow, {
  Background, Controls, Handle, MarkerType, MiniMap, Position, type Edge, type Node,
} from "react-flow-renderer";
import type { GraphData, GraphNode } from "@/lib/types";
import { Badge } from "@/components/ui";

const nodeTypes = { entity: EntityNode };

function EntityNode({ data }: { data: { label: string; type: string; color: string; size: number } }) {
  return (
    <div
      className="rounded-full border-2 bg-base-850 px-3 py-1.5 text-xs font-semibold text-slate-200 shadow-glow-sm transition-transform hover:scale-110"
      style={{ borderColor: data.color, boxShadow: `0 0 16px ${data.color}33` }}
    >
      <Handle type="target" position={Position.Top} style={{ opacity: 0 }} />
      <span style={{ color: data.color }}>●</span> {data.label}
      <Handle type="source" position={Position.Bottom} style={{ opacity: 0 }} />
    </div>
  );
}

export function KnowledgeGraph({
  data,
  onNodeClick,
  highlighted,
}: {
  data: GraphData | undefined;
  onNodeClick?: (node: GraphNode) => void;
  highlighted?: Set<string>;
}) {
  const [selected, setSelected] = useState<string | null>(null);

  const nodes: Node[] = useMemo(
    () =>
      (data?.nodes ?? []).map((n) => ({
        id: n.id,
        type: "entity",
        position: { x: (parseInt(n.id, 36) % 40) * 60, y: (parseInt(n.id, 36) % 30) * 80 },
        data: { label: n.label, type: n.type, color: n.color, size: n.size },
        style: {
          opacity: highlighted && highlighted.size > 0 && !highlighted.has(n.id) ? 0.15 : 1,
          transition: "opacity 0.3s",
        },
      })),
    [data, highlighted]
  );

  const edges: Edge[] = useMemo(
    () =>
      (data?.edges ?? []).map((e, i) => ({
        id: e.id || `e${i}`,
        source: e.source,
        target: e.target,
        label: e.label,
        animated: selected === e.source || selected === e.target,
        style: { stroke: "#3b4a72", strokeWidth: Math.max(1, e.weight) },
        labelStyle: { fill: "#8b9cc4", fontSize: 10 },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#3b4a72" },
      })),
    [data, selected]
  );

  const onNodeClickLocal = useCallback(
    (_e: React.MouseEvent, node: Node) => {
      setSelected(node.id);
      const gn = data?.nodes.find((n) => n.id === node.id);
      if (gn && onNodeClick) onNodeClick(gn);
    },
    [data, onNodeClick]
  );

  if (!data || !data.nodes.length) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-slate-500">
        The knowledge graph is empty. Ingest documents to populate it.
      </div>
    );
  }

  return (
    <div className="relative h-full w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodeClick={onNodeClickLocal}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        minZoom={0.2}
        maxZoom={2.5}
        defaultEdgeOptions={{ type: "default" }}
      >
        <Background color="#1a2342" gap={24} />
        <Controls className="!bg-base-800 !border-base-600 [&>button]:!bg-base-800 [&>button]:!border-base-600 [&>button]:!text-slate-300" />
        <MiniMap
          nodeColor={(n) => (n.data?.color as string) || "#6366f1"}
          maskColor="rgba(7,10,19,0.7)"
          className="!bg-base-800"
        />
      </ReactFlow>
      {selected && (
        <div className="absolute left-3 top-3 z-10 flex items-center gap-2">
          <Badge tone="brand">Node selected</Badge>
          <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => setSelected(null)}>
            Clear
          </button>
        </div>
      )}
    </div>
  );
}
