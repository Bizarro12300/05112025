"""SQLAlchemy database models."""
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(AsyncAttrs, DeclarativeBase):
    """Base class for all models."""

    pass


class Item(Base):
    """Represents a scraped/fetched item from any source."""

    __tablename__ = "items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(50), nullable=False, index=True)  # reddit, twitter, ph, etc.
    external_id = Column(String(255), nullable=True, unique=True)  # source-specific ID
    title = Column(Text, nullable=True)
    text = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    author = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=True, index=True)
    lang = Column(String(10), nullable=True)

    # Metrics (vary by source)
    upvotes = Column(Integer, nullable=True)
    score = Column(Integer, nullable=True)
    comments_count = Column(Integer, nullable=True)
    views = Column(Integer, nullable=True)
    likes = Column(Integer, nullable=True)
    stars = Column(Integer, nullable=True)
    forks = Column(Integer, nullable=True)
    replies = Column(Integer, nullable=True)
    rating = Column(Float, nullable=True)

    # App-specific
    app_id = Column(String(255), nullable=True)

    # Metadata
    tags = Column(JSON, nullable=True)  # Array of tags/keywords
    inserted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    signals = relationship("Signal", back_populates="item", cascade="all, delete-orphan")
    embeddings = relationship("Embedding", back_populates="item", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_source_created", "source", "created_at"),
        Index("idx_external_id", "external_id"),
    )

    def __repr__(self):
        return f"<Item(id={self.id}, source={self.source}, title={self.title[:50] if self.title else None})>"


class Keyword(Base):
    """User-defined or generated keywords for search."""

    __tablename__ = "keywords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(255), nullable=False, unique=True, index=True)
    added_by = Column(String(50), nullable=True)  # 'user' or 'auto'
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Keyword(id={self.id}, keyword={self.keyword})>"


class Ingestion(Base):
    """Tracks ingestion runs."""

    __tablename__ = "ingestions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(50), nullable=False, index=True)
    keyword = Column(String(255), nullable=True)
    since = Column(DateTime, nullable=True)
    until = Column(DateTime, nullable=True)
    fetched_count = Column(Integer, default=0)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False)  # pending, running, completed, failed
    error = Column(Text, nullable=True)

    __table_args__ = (Index("idx_ingestion_source_started", "source", "started_at"),)

    def __repr__(self):
        return f"<Ingestion(id={self.id}, source={self.source}, keyword={self.keyword}, status={self.status})>"


class Signal(Base):
    """NLP-derived signals from items."""

    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(Integer, ForeignKey("items.id", ondelete="CASCADE"), nullable=False)

    # Sentiment: -1 (negative) to 1 (positive)
    sentiment = Column(Float, nullable=True)

    # Need intent: 0 to 1 (probability user expresses a need/want)
    need_intent = Column(Float, nullable=True)

    # Complaint: 0 to 1 (probability user complains)
    complaint = Column(Float, nullable=True)

    # Topic assignment
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True)

    # Extracted keyphrases and entities
    keyphrases = Column(JSON, nullable=True)  # [{phrase: str, score: float}]
    entities = Column(JSON, nullable=True)  # [{text: str, label: str}]

    # Relationships
    item = relationship("Item", back_populates="signals")
    topic = relationship("Topic", back_populates="signals")

    __table_args__ = (Index("idx_signal_item", "item_id"),)

    def __repr__(self):
        return f"<Signal(id={self.id}, item_id={self.item_id}, need_intent={self.need_intent})>"


class Topic(Base):
    """Discovered topics from clustering."""

    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    label = Column(String(255), nullable=True)  # User-assigned or auto-generated
    keywords = Column(JSON, nullable=True)  # Top keywords for this topic
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    signals = relationship("Signal", back_populates="topic")

    def __repr__(self):
        return f"<Topic(id={self.id}, label={self.label})>"


class Embedding(Base):
    """Stores embeddings for items (optional)."""

    __tablename__ = "embeddings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(Integer, ForeignKey("items.id", ondelete="CASCADE"), nullable=False)
    model_name = Column(String(100), nullable=False)
    vector = Column(LargeBinary, nullable=False)  # Pickled numpy array or JSON

    # Relationships
    item = relationship("Item", back_populates="embeddings")

    __table_args__ = (Index("idx_embedding_item", "item_id"),)

    def __repr__(self):
        return f"<Embedding(id={self.id}, item_id={self.item_id}, model={self.model_name})>"
