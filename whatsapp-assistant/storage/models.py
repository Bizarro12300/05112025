# storage/models.py
"""
Database models for multi-agent platform with RAG support.
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from storage.db import Base


class Client(Base):
    """Client model representing a business or individual using the platform."""

    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    business_type = Column(String(100))  # rubro
    phone = Column(String(50))
    email = Column(String(100))
    policies = Column(Text)  # Business policies and rules
    business_hours = Column(String(200))  # e.g., "Lun-Vie 9:00-18:00"
    organization = Column(JSON)  # Organigrama: [{name, role, hierarchy}]
    can_do = Column(Text)  # What the assistant CAN do for this client
    cannot_do = Column(Text)  # What the assistant CANNOT do
    custom_instructions = Column(Text)  # Additional custom instructions
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    agents = relationship("Agent", back_populates="client", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Client(id={self.id}, name={self.name})>"


class Agent(Base):
    """Agent model representing an AI assistant with specific permissions and configuration."""

    __tablename__ = "agents"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)  # Purpose: ventas, soporte, asistente personal, etc.
    is_active = Column(Boolean, default=True, nullable=False)
    system_prompt = Column(Text)  # Generated prompt based on client knowledge
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    client = relationship("Client", back_populates="agents")
    permissions = relationship("Permission", back_populates="agent", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="agent", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Agent(id={self.id}, name={self.name}, active={self.is_active})>"


class Permission(Base):
    """Permission model defining which tools an agent can access."""

    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False, index=True)
    tool_name = Column(String(100), nullable=False)  # e.g., "calendar.list", "rag.retrieve", "output.audio"
    is_enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    agent = relationship("Agent", back_populates="permissions")

    def __repr__(self):
        return f"<Permission(agent_id={self.agent_id}, tool={self.tool_name}, enabled={self.is_enabled})>"


class Document(Base):
    """Document model representing uploaded files for knowledge base."""

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    file_type = Column(String(50))  # pdf, docx, txt, image, etc.
    file_size = Column(Integer)  # bytes
    ocr_applied = Column(Boolean, default=False)
    is_processed = Column(Boolean, default=False)
    processing_status = Column(String(50), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    client = relationship("Client", back_populates="documents")
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document(id={self.id}, filename={self.filename}, processed={self.is_processed})>"


class Chunk(Base):
    """Chunk model representing processed document segments with embeddings for RAG."""

    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)  # Order within document
    token_count = Column(Integer)
    embedding = Column(JSON)  # Store as JSON array (for SQLite compatibility)
    metadata = Column(JSON)  # Additional metadata like page numbers, sections, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    document = relationship("Document", back_populates="chunks")

    def __repr__(self):
        return f"<Chunk(id={self.id}, doc_id={self.document_id}, index={self.chunk_index})>"


class Conversation(Base):
    """Conversation model representing a chat session with a user."""

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True, index=True)  # Link to agent
    user_id = Column(String(100), nullable=False, index=True)  # WhatsApp phone number
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    agent = relationship("Agent", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Conversation(id={self.id}, user_id={self.user_id}, is_active={self.is_active})>"


class Message(Base):
    """Message model representing a single message in a conversation."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    tool_calls = Column(JSON)  # Store tool calls metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message(id={self.id}, role={self.role}, content={self.content[:50]}...)>"
