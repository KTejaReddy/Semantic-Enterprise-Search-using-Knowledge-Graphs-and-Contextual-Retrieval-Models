"""Knowledge Graph models: Entity, Relationship."""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Table, Text, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


document_entities = Table(
    "document_entities",
    Base.metadata,
    Column("document_id", ForeignKey("documents.id"), primary_key=True),
    Column("entity_id", ForeignKey("entities.id"), primary_key=True),
)


class Entity(Base):
    __tablename__ = "entities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    type: Mapped[str] = mapped_column(String(64), index=True)  # person, org, dept, project, policy, location, product, event, tech, topic
    normalized_name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    aliases: Mapped[str] = mapped_column(Text, default="[]")
    properties: Mapped[str] = mapped_column(Text, default="{}")
    source_count: Mapped[int] = mapped_column(Integer, default=0)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    is_core: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    documents: Mapped[List["Document"]] = relationship(
        secondary=document_entities, back_populates="entities", lazy="selectin"
    )
    relationships_out: Mapped[List["Relationship"]] = relationship(
        foreign_keys="Relationship.source_id",
        back_populates="source", cascade="all, delete-orphan", lazy="selectin",
    )
    relationships_in: Mapped[List["Relationship"]] = relationship(
        foreign_keys="Relationship.target_id",
        back_populates="target", cascade="all, delete-orphan", lazy="selectin",
    )

    @property
    def degree(self) -> int:
        return len(self.relationships_out) + len(self.relationships_in)

    def to_dict(self) -> dict:
        import json
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "normalized_name": self.normalized_name,
            "description": self.description,
            "aliases": json.loads(self.aliases or "[]"),
            "properties": json.loads(self.properties or "{}"),
            "source_count": self.source_count,
            "confidence": self.confidence,
            "is_core": self.is_core,
            "degree": self.degree,
        }


class Relationship(Base):
    __tablename__ = "relationships"
    __table_args__ = (UniqueConstraint("source_id", "target_id", "type", name="uq_rel_edge"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("entities.id"), index=True)
    target_id: Mapped[int] = mapped_column(ForeignKey("entities.id"), index=True)
    type: Mapped[str] = mapped_column(String(64), index=True)  # works_on, member_of, authored, located_in, related_to, ...
    label: Mapped[str] = mapped_column(String(128), default="")
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence: Mapped[str] = mapped_column(Text, default="")
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    source: Mapped[Entity] = relationship(foreign_keys=[source_id], back_populates="relationships_out", lazy="selectin")
    target: Mapped[Entity] = relationship(foreign_keys=[target_id], back_populates="relationships_in", lazy="selectin")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "type": self.type,
            "label": self.label,
            "weight": self.weight,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "source_document_id": self.source_document_id,
            "source_name": self.source.name if self.source else "",
            "target_name": self.target.name if self.target else "",
        }
