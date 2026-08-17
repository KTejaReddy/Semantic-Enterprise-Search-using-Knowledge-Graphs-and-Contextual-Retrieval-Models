"""Knowledge Graph routes: explorer, analytics, path, communities, entities CRUD."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.user import User
from app.schemas.graph import (
    CommunityOut, EntityCreate, EntityOut, EntityUpdate, RelationshipCreate, RelationshipOut
)
from app.services.graph_service import graph_service

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("/query")
def query_graph(
    type_filter: str = "",
    search: str = "",
    limit: int = Query(200, ge=1, le=2000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return graph_service.query_graph(
        db,
        filters={"type": type_filter} if type_filter else {},
        types=[type_filter] if type_filter else [],
        search=search,
        limit=limit,
    )


@router.get("/stats")
def graph_stats(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return graph_service.query_graph(db, limit=1)["stats"]


@router.get("/entities")
def list_entities(
    q: str = "",
    etype: str = "",
    limit: int = Query(200, ge=1, le=2000),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from app.repositories.graph_repo import EntityRepository
    ents = EntityRepository(db).search(q, etype, limit)
    return [e.to_dict() for e in ents]


@router.get("/entities/types")
def entity_types(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.repositories.graph_repo import EntityRepository
    return EntityRepository(db).types_with_counts()


@router.get("/entities/{entity_id}", response_model=EntityOut)
def get_entity(entity_id: int, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    from app.repositories.graph_repo import EntityRepository
    e = EntityRepository(db).get_or_404(entity_id)
    return e.to_dict()


@router.post("/entities", response_model=EntityOut)
def create_entity(body: EntityCreate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("graph.write"))):
    from app.repositories.graph_repo import EntityRepository
    import json
    repo = EntityRepository(db)
    existing = repo.get_by_name(body.name)
    if existing:
        return existing.to_dict()
    e = repo.create(
        name=body.name,
        normalized_name=body.name.lower(),
        type=body.type,
        description=body.description,
        aliases=json.dumps(body.aliases),
        properties=json.dumps(body.properties),
        confidence=0.8,
        source_count=1,
    )
    return e.to_dict()


@router.patch("/entities/{entity_id}", response_model=EntityOut)
def update_entity(entity_id: int, body: EntityUpdate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("graph.write"))):
    from app.repositories.graph_repo import EntityRepository
    import json
    repo = EntityRepository(db)
    e = repo.get_or_404(entity_id)
    if body.name is not None:
        e.name = body.name
        e.normalized_name = body.name.lower()
    if body.type is not None:
        e.type = body.type
    if body.description is not None:
        e.description = body.description
    if body.aliases is not None:
        e.aliases = json.dumps(body.aliases)
    if body.is_core is not None:
        e.is_core = body.is_core
    if body.properties is not None:
        e.properties = json.dumps(body.properties)
    db.commit()
    return e.to_dict()


@router.delete("/entities/{entity_id}")
def delete_entity(entity_id: int, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("graph.write"))):
    from app.repositories.graph_repo import EntityRepository
    EntityRepository(db).get_or_404(entity_id)
    EntityRepository(db).delete(entity_id)
    return {"message": "Entity deleted"}


@router.get("/entities/{entity_id}/neighbors")
def entity_neighbors(entity_id: int, depth: int = Query(2, ge=1, le=4),
                     db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return graph_service.neighbors(db, entity_id, depth=depth)


@router.get("/relationships")
def list_relationships(limit: int = Query(500, ge=1, le=5000),
                       db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.repositories.graph_repo import RelationshipRepository
    rels = RelationshipRepository(db).list(limit)
    return [r.to_dict() for r in rels]


@router.post("/relationships")
def create_relationship(body: RelationshipCreate, db: Session = Depends(get_db),
                        user: User = Depends(require_permission("graph.write"))):
    from app.repositories.graph_repo import RelationshipRepository
    repo = RelationshipRepository(db)
    existing = repo.existing(body.source_id, body.target_id, body.type)
    if existing:
        return existing.to_dict()
    r = repo.create(
        source_id=body.source_id, target_id=body.target_id, type=body.type,
        label=body.label or body.type.replace("_", " "),
        weight=body.weight, evidence=body.evidence, confidence=0.8,
    )
    return r.to_dict()


@router.delete("/relationships/{rel_id}")
def delete_relationship(rel_id: int, db: Session = Depends(get_db),
                        user: User = Depends(require_permission("graph.write"))):
    from app.repositories.graph_repo import RelationshipRepository
    RelationshipRepository(db).delete(rel_id)
    return {"message": "Relationship deleted"}


# --- Analytics ----------------------------------------------------------------
@router.get("/centrality/{metric}")
def centrality(metric: str, limit: int = Query(20, ge=1, le=100),
               db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if metric not in ("degree", "betweenness", "closeness", "pagerank", "eigenvector"):
        from app.core.exceptions import ValidationError
        raise ValidationError("Invalid centrality metric")
    return graph_service.centrality(db, metric, limit)


@router.get("/path")
def shortest_path(source_id: int, target_id: int, max_depth: int = Query(6, ge=1, le=10),
                  db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return graph_service.shortest_path(db, source_id, target_id, max_depth)


@router.get("/communities")
def communities(method: str = Query("louvain", pattern="^(louvain|label_propagation|greedy)$"),
                min_cluster_size: int = Query(2, ge=1, le=50),
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return graph_service.communities(db, method, min_cluster_size)


@router.get("/relationship-types")
def relationship_types(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return graph_service.relationship_types(db)
