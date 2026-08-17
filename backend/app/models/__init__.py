"""SQLAlchemy models registry.

Importing this package ensures every model is registered with
Base.metadata so `create_all` and Alembic autogenerate see them all.
"""

from app.models.user import Role, User, Permission
from app.models.document import (
    Document,
    DocumentVersion,
    DocumentChunk,
    DocumentTopic,
    DocumentLink,
    DuplicateGroup,
)
from app.models.graph import Entity, Relationship
from app.models.ai import (
    AIProvider,
    PromptTemplate,
    PromptRun,
    InferenceLog,
    EmbeddingModel,
)
from app.models.system import (
    AuditLog,
    Notification,
    Setting,
    TaskJob,
    Report,
    KnowledgeTimelineEvent,
    Recommendation,
    SearchHistory,
    Message,
    CollaborationSpace,
)

__all__ = [
    "Role",
    "User",
    "Permission",
    "Document",
    "DocumentVersion",
    "DocumentChunk",
    "DocumentTopic",
    "DocumentLink",
    "DuplicateGroup",
    "Entity",
    "Relationship",
    "AIProvider",
    "PromptTemplate",
    "PromptRun",
    "InferenceLog",
    "EmbeddingModel",
    "AuditLog",
    "Notification",
    "Setting",
    "TaskJob",
    "Report",
    "KnowledgeTimelineEvent",
    "Recommendation",
    "SearchHistory",
    "Message",
    "CollaborationSpace",
]
