# api/conversations.py
"""
Conversation and message history API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional

from storage.db import get_session
from storage.models import Conversation, Message, Agent
from core.logger import log

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


# Response models
class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    tool_calls: Optional[dict]
    created_at: str

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    id: int
    agent_id: Optional[int]
    user_id: str
    is_active: bool
    created_at: str
    updated_at: Optional[str]

    class Config:
        from_attributes = True


class ConversationDetailResponse(ConversationResponse):
    agent_name: Optional[str]
    message_count: int
    messages: List[MessageResponse]


@router.get("/", response_model=List[ConversationResponse])
async def list_conversations(
    agent_id: Optional[int] = None,
    user_id: Optional[str] = None,
    is_active: Optional[bool] = None,
    limit: int = 100,
    offset: int = 0,
    session: AsyncSession = Depends(get_session)
):
    """List conversations with optional filters."""
    try:
        query = select(Conversation)

        if agent_id is not None:
            query = query.where(Conversation.agent_id == agent_id)

        if user_id is not None:
            query = query.where(Conversation.user_id == user_id)

        if is_active is not None:
            query = query.where(Conversation.is_active == is_active)

        result = await session.execute(
            query.order_by(Conversation.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        conversations = result.scalars().all()

        return [
            ConversationResponse(
                id=conv.id,
                agent_id=conv.agent_id,
                user_id=conv.user_id,
                is_active=conv.is_active,
                created_at=conv.created_at.isoformat() if conv.created_at else "",
                updated_at=conv.updated_at.isoformat() if conv.updated_at else None
            )
            for conv in conversations
        ]

    except Exception as e:
        log.error(f"Error listing conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: int,
    include_messages: bool = True,
    message_limit: int = 100,
    session: AsyncSession = Depends(get_session)
):
    """Get conversation details with messages."""
    try:
        # Get conversation
        result = await session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conversation = result.scalars().first()

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # Get agent name
        agent_name = None
        if conversation.agent_id:
            agent_result = await session.execute(
                select(Agent).where(Agent.id == conversation.agent_id)
            )
            agent = agent_result.scalars().first()
            if agent:
                agent_name = agent.name

        # Get messages
        messages = []
        message_count = 0
        if include_messages:
            msg_result = await session.execute(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at)
                .limit(message_limit)
            )
            msg_list = msg_result.scalars().all()
            message_count = len(msg_list)

            messages = [
                MessageResponse(
                    id=msg.id,
                    role=msg.role,
                    content=msg.content,
                    tool_calls=msg.tool_calls,
                    created_at=msg.created_at.isoformat() if msg.created_at else ""
                )
                for msg in msg_list
            ]

        return ConversationDetailResponse(
            id=conversation.id,
            agent_id=conversation.agent_id,
            user_id=conversation.user_id,
            is_active=conversation.is_active,
            created_at=conversation.created_at.isoformat() if conversation.created_at else "",
            updated_at=conversation.updated_at.isoformat() if conversation.updated_at else None,
            agent_name=agent_name,
            message_count=message_count,
            messages=messages
        )

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error getting conversation {conversation_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Delete a conversation and its messages."""
    try:
        result = await session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conversation = result.scalars().first()

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        await session.delete(conversation)
        await session.commit()

        log.info(f"Deleted conversation: {conversation_id}")

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error deleting conversation {conversation_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{conversation_id}/export")
async def export_conversation(
    conversation_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Export conversation as CSV."""
    try:
        # Get conversation
        result = await session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conversation = result.scalars().first()

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        # Get messages
        msg_result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        messages = msg_result.scalars().all()

        # Format as CSV
        csv_lines = ["Timestamp,Role,Content"]
        for msg in messages:
            timestamp = msg.created_at.isoformat() if msg.created_at else ""
            content = msg.content.replace('"', '""')  # Escape quotes
            csv_lines.append(f'"{timestamp}","{msg.role}","{content}"')

        csv_content = "\n".join(csv_lines)

        return {
            "conversation_id": conversation_id,
            "user_id": conversation.user_id,
            "message_count": len(messages),
            "csv": csv_content
        }

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error exporting conversation {conversation_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
