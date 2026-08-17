"""Knowledge Graph service.

Builds an in-memory NetworkX graph from the entity/relationship tables for
analytics (shortest path, centrality, community detection) and produces
Cytoscape/React-Flow-ready payloads for the interactive explorer.
"""

import json
import logging
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx

from app.models.graph import Entity, Relationship
from app.repositories.graph_repo import EntityRepository, RelationshipRepository

logger = logging.getLogger(__name__)

TYPE_COLORS = {
    "person": "#818cf8",
    "org": "#f472b6",
    "department": "#fb923c",
    "project": "#34d399",
    "policy": "#f87171",
    "location": "#38bdf8",
    "product": "#fbbf24",
    "event": "#c084fc",
    "technology": "#2dd4bf",
    "topic": "#94a3b8",
}


class GraphService:
    # ------------------------------------------------------------------
    def build_graph(self, db, entity_ids: Optional[List[int]] = None) -> nx.Graph:
        """Materialize a NetworkX graph from the DB (optionally a subgraph)."""
        ent_repo = EntityRepository(db)
        rel_repo = RelationshipRepository(db)
        if entity_ids:
            entities = [ent_repo.get(eid) for eid in entity_ids if ent_repo.get(eid)]
        else:
            entities = ent_repo.list(limit=2000)
        ids = {e.id for e in entities}
        G = nx.Graph()
        for e in entities:
            G.add_node(
                e.id,
                id=e.id,
                name=e.name,
                type=e.type,
                source_count=e.source_count,
                confidence=e.confidence,
            )
        rels = rel_repo.list(limit=5000)
        for r in rels:
            if r.source_id in ids and r.target_id in ids:
                G.add_edge(r.source_id, r.target_id, type=r.type, weight=r.weight, id=r.id)
        return G

    # ------------------------------------------------------------------
    def query_graph(self, db, filters: Dict[str, Any] | None = None, types: Optional[List[str]] = None,
                    search: str = "", limit: int = 200, include_documents: bool = True) -> Dict[str, Any]:
        ent_repo = EntityRepository(db)
        rel_repo = RelationshipRepository(db)
        filters = filters or {}

        entities = ent_repo.list(limit=4000)
        if types:
            entities = [e for e in entities if e.type in types]
        if search:
            sl = search.lower()
            entities = [e for e in entities if sl in e.name.lower()]
        if filters.get("type"):
            entities = [e for e in entities if e.type == filters["type"]]

        # Core-first ordering
        entities.sort(key=lambda e: (e.source_count, e.degree), reverse=True)
        selected_ids = {e.id for e in entities[:limit]}

        edges = rel_repo.list(limit=8000)
        nodes = []
        for e in entities:
            if e.id not in selected_ids:
                continue
            nodes.append(self._node_payload(e))
        seen = set()
        edge_list = []
        for r in edges:
            if r.source_id in selected_ids and r.target_id in selected_ids:
                key = tuple(sorted((r.source_id, r.target_id)))
                if key in seen:
                    continue
                seen.add(key)
                edge_list.append(self._edge_payload(r))

        type_counts = ent_repo.types_with_counts()
        stats = {
            "nodes": len(nodes),
            "edges": len(edge_list),
            "entity_types": {t["type"]: t["count"] for t in type_counts},
            "relationship_types": {t["type"]: t["count"] for t in rel_repo.type_counts()},
        }
        return {"nodes": nodes, "edges": edge_list, "stats": stats}

    def _node_payload(self, e: Entity) -> Dict[str, Any]:
        return {
            "id": str(e.id),
            "label": e.name,
            "type": e.type,
            "color": TYPE_COLORS.get(e.type, "#94a3b8"),
            "size": min(60, 12 + e.source_count * 3),
            "source_count": e.source_count,
            "confidence": e.confidence,
            "degree": e.degree,
            "is_core": e.is_core,
        }

    def _edge_payload(self, r: Relationship) -> Dict[str, Any]:
        return {
            "id": str(r.id),
            "source": str(r.source_id),
            "target": str(r.target_id),
            "type": r.type,
            "label": r.label or r.type.replace("_", " "),
            "weight": r.weight,
            "confidence": r.confidence,
            "evidence": r.evidence,
        }

    # ------------------------------------------------------------------
    # Analytics
    # ------------------------------------------------------------------
    def centrality(self, db, metric: str = "degree", limit: int = 20) -> List[Dict[str, Any]]:
        G = self.build_graph(db)
        if G.number_of_nodes() == 0:
            return []
        funcs = {
            "degree": nx.degree_centrality,
            "betweenness": nx.betweenness_centrality,
            "closeness": nx.closeness_centrality,
            "pagerank": nx.pagerank,
            "eigenvector": lambda g: nx.eigenvector_centrality(g, max_iter=200),
        }
        try:
            scores = funcs[metric](G)
        except Exception as exc:
            logger.warning("Centrality %s failed (%s); falling back to degree", metric, exc)
            scores = nx.degree_centrality(G)
        rows = sorted(scores.items(), key=lambda x: -x[1])[:limit]
        return [
            {
                "entity_id": eid,
                "name": G.nodes[eid].get("name", str(eid)),
                "type": G.nodes[eid].get("type", "topic"),
                "score": round(float(score), 4),
            }
            for eid, score in rows
        ]

    def shortest_path(self, db, source_id: int, target_id: int, max_depth: int = 6) -> Dict[str, Any]:
        G = self.build_graph(db)
        if source_id not in G or target_id not in G:
            return {"found": False, "path": [], "length": 0, "distance": 0.0}
        if source_id == target_id:
            return {
                "found": True,
                "path": [{"entity_id": source_id, "name": G.nodes[source_id].get("name", ""), "type": G.nodes[source_id].get("type", "")}],
                "length": 0,
                "distance": 0.0,
            }
        try:
            if not nx.has_path(G, source_id, target_id):
                return {"found": False, "path": [], "length": 0, "distance": 0.0}
            nodes = nx.shortest_path(G, source_id, target_id)
            if len(nodes) - 1 > max_depth:
                return {"found": False, "path": [], "length": 0, "distance": 0.0,
                        "reason": f"Path length {len(nodes)-1} exceeds max depth {max_depth}"}
            dist = nx.shortest_path_length(G, source_id, target_id, weight="weight")
            path = [
                {"entity_id": nid, "name": G.nodes[nid].get("name", str(nid)), "type": G.nodes[nid].get("type", "")}
                for nid in nodes
            ]
            return {"found": True, "path": path, "length": len(nodes) - 1, "distance": round(dist, 3)}
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return {"found": False, "path": [], "length": 0, "distance": 0.0}

    def communities(self, db, method: str = "louvain", min_cluster_size: int = 2) -> List[Dict[str, Any]]:
        G = self.build_graph(db)
        if G.number_of_nodes() == 0:
            return []
        try:
            if method == "louvain":
                communities = list(nx.community.louvain_communities(G, seed=42))
            elif method == "label_propagation":
                communities = list(nx.community.asyn_lpa_communities(G))
            else:
                communities = list(nx.community.greedy_modularity_communities(G))
        except Exception as exc:
            logger.warning("Community detection %s failed (%s)", method, exc)
            communities = [set(G.nodes())]
        result = []
        for i, comm in enumerate(communities):
            if len(comm) < min_cluster_size:
                continue
            sub = G.subgraph(comm)
            members = [
                {"entity_id": nid, "name": G.nodes[nid].get("name", str(nid)), "type": G.nodes[nid].get("type", "")}
                for nid in comm
            ]
            members.sort(key=lambda m: sub.degree(m["entity_id"]), reverse=True)
            top = members[0]["name"] if members else ""
            density = nx.density(sub) if len(comm) > 1 else 1.0
            result.append({
                "id": i,
                "name": f"Community {i + 1}",
                "size": len(comm),
                "entities": members[:30],
                "top_entity": top,
                "density": round(density, 3),
            })
        result.sort(key=lambda c: -c["size"])
        return result

    def neighbors(self, db, entity_id: int, depth: int = 2, limit: int = 60) -> Dict[str, Any]:
        ent_repo = EntityRepository(db)
        e = ent_repo.get(entity_id)
        if e is None:
            return {"center": None, "nodes": [], "edges": []}
        G = self.build_graph(db)
        nodes = {entity_id}
        for _ in range(depth):
            frontier = set()
            for nid in nodes:
                frontier |= set(G.neighbors(nid))
            nodes |= frontier
        nodes = list(nodes)[:limit]
        node_map = {nid: G.nodes[nid] for nid in nodes}
        edges = []
        for a in nodes:
            for b in nodes:
                if G.has_edge(a, b) and a < b:
                    edges.append({
                        "source": str(a), "target": str(b),
                        "type": G.edges[a, b].get("type", "related_to"),
                    })
        payload_nodes = [
            {
                "id": str(nid),
                "label": node_map[nid].get("name", str(nid)),
                "type": node_map[nid].get("type", "topic"),
                "color": TYPE_COLORS.get(node_map[nid].get("type", "topic"), "#94a3b8"),
                "size": 40 if nid != entity_id else 55,
            }
            for nid in nodes
        ]
        return {
            "center": self._node_payload(e),
            "nodes": payload_nodes,
            "edges": edges,
        }

    def relationship_types(self, db) -> List[Dict[str, int]]:
        return RelationshipRepository(db).type_counts()


graph_service = GraphService()
