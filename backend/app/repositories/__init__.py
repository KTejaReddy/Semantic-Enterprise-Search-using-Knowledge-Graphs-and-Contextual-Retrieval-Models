"""Repository layer — data access abstractions over SQLAlchemy."""

from app.repositories.base import BaseRepository
from app.repositories.user_repo import RoleRepository, UserRepository
from app.repositories.document_repo import (
    DocumentChunkRepository, DocumentLinkRepository, DocumentRepository,
    DocumentTopicRepository, DocumentVersionRepository, DuplicateGroupRepository,
)
from app.repositories.graph_repo import EntityRepository, RelationshipRepository
from app.repositories.ai_repo import (
    AIProviderRepository, EmbeddingModelRepository, InferenceLogRepository,
    PromptRepository, PromptRunRepository,
)
from app.repositories.system_repo import (
    AuditLogRepository, NotificationRepository, SettingRepository,
    TaskJobRepository, TimelineRepository,
)

__all__ = [
    "BaseRepository",
    "RoleRepository",
    "UserRepository",
    "DocumentRepository",
    "DocumentChunkRepository",
    "DocumentLinkRepository",
    "DocumentTopicRepository",
    "DocumentVersionRepository",
    "DuplicateGroupRepository",
    "EntityRepository",
    "RelationshipRepository",
    "AIProviderRepository",
    "EmbeddingModelRepository",
    "InferenceLogRepository",
    "PromptRepository",
    "PromptRunRepository",
    "AuditLogRepository",
    "NotificationRepository",
    "SettingRepository",
    "TaskJobRepository",
    "TimelineRepository",
]
