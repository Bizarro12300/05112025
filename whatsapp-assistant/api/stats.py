# api/stats.py
"""
Statistics and dashboard API endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from storage.db import get_session
from storage.models import Client, Agent, Document, Conversation, Message
from core.logger import log

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/dashboard")
async def get_dashboard_stats(session: AsyncSession = Depends(get_session)):
    """Get dashboard statistics."""
    try:
        # Total clients
        client_count_result = await session.execute(
            select(func.count(Client.id)).where(Client.is_active == True)
        )
        total_clients = client_count_result.scalar() or 0

        # Total agents
        agent_count_result = await session.execute(
            select(func.count(Agent.id)).where(Agent.is_active == True)
        )
        total_agents = agent_count_result.scalar() or 0

        # Total documents
        doc_count_result = await session.execute(
            select(func.count(Document.id))
        )
        total_documents = doc_count_result.scalar() or 0

        # Processed documents
        processed_doc_result = await session.execute(
            select(func.count(Document.id)).where(Document.is_processed == True)
        )
        processed_documents = processed_doc_result.scalar() or 0

        # Total conversations
        conv_count_result = await session.execute(
            select(func.count(Conversation.id))
        )
        total_conversations = conv_count_result.scalar() or 0

        # Active conversations
        active_conv_result = await session.execute(
            select(func.count(Conversation.id)).where(Conversation.is_active == True)
        )
        active_conversations = active_conv_result.scalar() or 0

        # Total messages
        msg_count_result = await session.execute(
            select(func.count(Message.id))
        )
        total_messages = msg_count_result.scalar() or 0

        # Messages today
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        msg_today_result = await session.execute(
            select(func.count(Message.id))
            .where(Message.created_at >= today)
        )
        messages_today = msg_today_result.scalar() or 0

        # Messages this week
        week_ago = datetime.now() - timedelta(days=7)
        msg_week_result = await session.execute(
            select(func.count(Message.id))
            .where(Message.created_at >= week_ago)
        )
        messages_this_week = msg_week_result.scalar() or 0

        return {
            "clients": {
                "total": total_clients
            },
            "agents": {
                "total": total_agents
            },
            "documents": {
                "total": total_documents,
                "processed": processed_documents,
                "pending": total_documents - processed_documents
            },
            "conversations": {
                "total": total_conversations,
                "active": active_conversations
            },
            "messages": {
                "total": total_messages,
                "today": messages_today,
                "this_week": messages_this_week
            }
        }

    except Exception as e:
        log.error(f"Error getting dashboard stats: {e}")
        return {
            "error": str(e),
            "clients": {"total": 0},
            "agents": {"total": 0},
            "documents": {"total": 0, "processed": 0, "pending": 0},
            "conversations": {"total": 0, "active": 0},
            "messages": {"total": 0, "today": 0, "this_week": 0}
        }


@router.get("/agents/{agent_id}")
async def get_agent_stats(agent_id: int, session: AsyncSession = Depends(get_session)):
    """Get statistics for a specific agent."""
    try:
        # Conversation count
        conv_count_result = await session.execute(
            select(func.count(Conversation.id)).where(Conversation.agent_id == agent_id)
        )
        conversation_count = conv_count_result.scalar() or 0

        # Message count
        msg_count_result = await session.execute(
            select(func.count(Message.id))
            .join(Conversation)
            .where(Conversation.agent_id == agent_id)
        )
        message_count = msg_count_result.scalar() or 0

        # Average messages per conversation
        avg_messages = message_count / conversation_count if conversation_count > 0 else 0

        return {
            "agent_id": agent_id,
            "conversations": conversation_count,
            "messages": message_count,
            "avg_messages_per_conversation": round(avg_messages, 2)
        }

    except Exception as e:
        log.error(f"Error getting agent stats: {e}")
        return {
            "error": str(e),
            "agent_id": agent_id,
            "conversations": 0,
            "messages": 0,
            "avg_messages_per_conversation": 0
        }
