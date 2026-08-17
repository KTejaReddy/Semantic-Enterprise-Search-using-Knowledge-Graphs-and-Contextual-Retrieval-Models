"""API router aggregation — mount all v1 modules."""

from fastapi import APIRouter

from app.api.v1 import admin, ai, analytics, assistant, auth, documents, graph, lab, search, system, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(documents.router)
api_router.include_router(graph.router)
api_router.include_router(search.router)
api_router.include_router(assistant.router)
api_router.include_router(ai.router)
api_router.include_router(admin.router)
api_router.include_router(analytics.router)
api_router.include_router(system.router)
api_router.include_router(lab.router)
