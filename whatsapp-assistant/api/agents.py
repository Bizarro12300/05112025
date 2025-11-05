# api/agents.py
"""
Agent management API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import List, Optional

from storage.db import get_session
from storage.models import Agent, Client, Permission, Conversation, Message
from core.logger import log

router = APIRouter(prefix="/api/agents", tags=["agents"])


# Request/Response models
class PermissionSchema(BaseModel):
    tool_name: str
    is_enabled: bool = True


class AgentCreate(BaseModel):
    client_id: int
    name: str
    description: Optional[str] = None
    is_active: bool = True
    permissions: List[PermissionSchema] = []


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    system_prompt: Optional[str] = None


class AgentResponse(BaseModel):
    id: int
    client_id: int
    name: str
    description: Optional[str]
    is_active: bool
    system_prompt: Optional[str]
    created_at: str
    updated_at: Optional[str]

    class Config:
        from_attributes = True


class AgentDetailResponse(AgentResponse):
    permissions: List[dict]
    conversation_count: int
    message_count: int


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    client_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    session: AsyncSession = Depends(get_session)
):
    """List all agents with optional filters."""
    try:
        query = select(Agent)

        if client_id is not None:
            query = query.where(Agent.client_id == client_id)

        if is_active is not None:
            query = query.where(Agent.is_active == is_active)

        result = await session.execute(query.order_by(Agent.created_at.desc()))
        agents = result.scalars().all()

        return [
            AgentResponse(
                id=agent.id,
                client_id=agent.client_id,
                name=agent.name,
                description=agent.description,
                is_active=agent.is_active,
                system_prompt=agent.system_prompt,
                created_at=agent.created_at.isoformat() if agent.created_at else "",
                updated_at=agent.updated_at.isoformat() if agent.updated_at else None
            )
            for agent in agents
        ]

    except Exception as e:
        log.error(f"Error listing agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{agent_id}", response_model=AgentDetailResponse)
async def get_agent(agent_id: int, session: AsyncSession = Depends(get_session)):
    """Get agent details including permissions and stats."""
    try:
        result = await session.execute(
            select(Agent).where(Agent.id == agent_id)
        )
        agent = result.scalars().first()

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        # Get permissions
        perm_result = await session.execute(
            select(Permission).where(Permission.agent_id == agent_id)
        )
        permissions = perm_result.scalars().all()

        # Get conversation count
        conv_count_result = await session.execute(
            select(func.count(Conversation.id)).where(Conversation.agent_id == agent_id)
        )
        conversation_count = conv_count_result.scalar() or 0

        # Get message count
        msg_count_result = await session.execute(
            select(func.count(Message.id))
            .join(Conversation)
            .where(Conversation.agent_id == agent_id)
        )
        message_count = msg_count_result.scalar() or 0

        return AgentDetailResponse(
            id=agent.id,
            client_id=agent.client_id,
            name=agent.name,
            description=agent.description,
            is_active=agent.is_active,
            system_prompt=agent.system_prompt,
            created_at=agent.created_at.isoformat() if agent.created_at else "",
            updated_at=agent.updated_at.isoformat() if agent.updated_at else None,
            permissions=[
                {"tool_name": p.tool_name, "is_enabled": p.is_enabled}
                for p in permissions
            ],
            conversation_count=conversation_count,
            message_count=message_count
        )

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error getting agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=AgentResponse, status_code=201)
async def create_agent(data: AgentCreate, session: AsyncSession = Depends(get_session)):
    """Create a new agent."""
    try:
        # Verify client exists
        client_result = await session.execute(
            select(Client).where(Client.id == data.client_id)
        )
        client = client_result.scalars().first()

        if not client:
            raise HTTPException(status_code=404, detail="Client not found")

        # Create agent
        agent = Agent(
            client_id=data.client_id,
            name=data.name,
            description=data.description,
            is_active=data.is_active
        )
        session.add(agent)
        await session.flush()

        # Create permissions
        for perm_data in data.permissions:
            permission = Permission(
                agent_id=agent.id,
                tool_name=perm_data.tool_name,
                is_enabled=perm_data.is_enabled
            )
            session.add(permission)

        await session.commit()
        await session.refresh(agent)

        log.info(f"Created agent: {agent.name} (ID: {agent.id})")

        return AgentResponse(
            id=agent.id,
            client_id=agent.client_id,
            name=agent.name,
            description=agent.description,
            is_active=agent.is_active,
            system_prompt=agent.system_prompt,
            created_at=agent.created_at.isoformat() if agent.created_at else "",
            updated_at=agent.updated_at.isoformat() if agent.updated_at else None
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error creating agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int,
    data: AgentUpdate,
    session: AsyncSession = Depends(get_session)
):
    """Update an existing agent."""
    try:
        result = await session.execute(
            select(Agent).where(Agent.id == agent_id)
        )
        agent = result.scalars().first()

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        # Update fields
        if data.name is not None:
            agent.name = data.name
        if data.description is not None:
            agent.description = data.description
        if data.is_active is not None:
            agent.is_active = data.is_active
        if data.system_prompt is not None:
            agent.system_prompt = data.system_prompt

        await session.commit()
        await session.refresh(agent)

        log.info(f"Updated agent: {agent.id}")

        return AgentResponse(
            id=agent.id,
            client_id=agent.client_id,
            name=agent.name,
            description=agent.description,
            is_active=agent.is_active,
            system_prompt=agent.system_prompt,
            created_at=agent.created_at.isoformat() if agent.created_at else "",
            updated_at=agent.updated_at.isoformat() if agent.updated_at else None
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error updating agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: int, session: AsyncSession = Depends(get_session)):
    """Delete an agent."""
    try:
        result = await session.execute(
            select(Agent).where(Agent.id == agent_id)
        )
        agent = result.scalars().first()

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        await session.delete(agent)
        await session.commit()

        log.info(f"Deleted agent: {agent_id}")

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error deleting agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{agent_id}/permissions", status_code=201)
async def add_permission(
    agent_id: int,
    permission: PermissionSchema,
    session: AsyncSession = Depends(get_session)
):
    """Add a permission to an agent."""
    try:
        # Verify agent exists
        agent_result = await session.execute(
            select(Agent).where(Agent.id == agent_id)
        )
        agent = agent_result.scalars().first()

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        # Check if permission already exists
        existing = await session.execute(
            select(Permission)
            .where(Permission.agent_id == agent_id)
            .where(Permission.tool_name == permission.tool_name)
        )
        if existing.scalars().first():
            raise HTTPException(status_code=400, detail="Permission already exists")

        # Create permission
        perm = Permission(
            agent_id=agent_id,
            tool_name=permission.tool_name,
            is_enabled=permission.is_enabled
        )
        session.add(perm)
        await session.commit()

        log.info(f"Added permission {permission.tool_name} to agent {agent_id}")
        return {"status": "success", "message": "Permission added"}

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error adding permission: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{agent_id}/permissions/{tool_name}", status_code=204)
async def remove_permission(
    agent_id: int,
    tool_name: str,
    session: AsyncSession = Depends(get_session)
):
    """Remove a permission from an agent."""
    try:
        result = await session.execute(
            select(Permission)
            .where(Permission.agent_id == agent_id)
            .where(Permission.tool_name == tool_name)
        )
        permission = result.scalars().first()

        if not permission:
            raise HTTPException(status_code=404, detail="Permission not found")

        await session.delete(permission)
        await session.commit()

        log.info(f"Removed permission {tool_name} from agent {agent_id}")

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error removing permission: {e}")
        raise HTTPException(status_code=500, detail=str(e))
