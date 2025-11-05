# api/clients.py
"""
Client and knowledge base management API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import List, Optional

from storage.db import get_session
from storage.models import Client, Agent, Document
from core.logger import log

router = APIRouter(prefix="/api/clients", tags=["clients"])


# Request/Response models
class OrganizationMember(BaseModel):
    name: str
    role: str
    hierarchy: int


class ClientCreate(BaseModel):
    name: str
    business_type: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    policies: Optional[str] = None
    business_hours: Optional[str] = None
    organization: Optional[List[OrganizationMember]] = []
    can_do: Optional[str] = None
    cannot_do: Optional[str] = None
    custom_instructions: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    business_type: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    policies: Optional[str] = None
    business_hours: Optional[str] = None
    organization: Optional[List[OrganizationMember]] = None
    can_do: Optional[str] = None
    cannot_do: Optional[str] = None
    custom_instructions: Optional[str] = None
    is_active: Optional[bool] = None


class ClientResponse(BaseModel):
    id: int
    name: str
    business_type: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    policies: Optional[str]
    business_hours: Optional[str]
    organization: Optional[List[dict]]
    can_do: Optional[str]
    cannot_do: Optional[str]
    custom_instructions: Optional[str]
    is_active: bool
    created_at: str
    updated_at: Optional[str]

    class Config:
        from_attributes = True


class ClientDetailResponse(ClientResponse):
    agent_count: int
    document_count: int
    processed_document_count: int


@router.get("/", response_model=List[ClientResponse])
async def list_clients(
    is_active: Optional[bool] = None,
    session: AsyncSession = Depends(get_session)
):
    """List all clients."""
    try:
        query = select(Client)

        if is_active is not None:
            query = query.where(Client.is_active == is_active)

        result = await session.execute(query.order_by(Client.created_at.desc()))
        clients = result.scalars().all()

        return [
            ClientResponse(
                id=client.id,
                name=client.name,
                business_type=client.business_type,
                phone=client.phone,
                email=client.email,
                policies=client.policies,
                business_hours=client.business_hours,
                organization=client.organization,
                can_do=client.can_do,
                cannot_do=client.cannot_do,
                custom_instructions=client.custom_instructions,
                is_active=client.is_active,
                created_at=client.created_at.isoformat() if client.created_at else "",
                updated_at=client.updated_at.isoformat() if client.updated_at else None
            )
            for client in clients
        ]

    except Exception as e:
        log.error(f"Error listing clients: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{client_id}", response_model=ClientDetailResponse)
async def get_client(client_id: int, session: AsyncSession = Depends(get_session)):
    """Get client details with stats."""
    try:
        result = await session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalars().first()

        if not client:
            raise HTTPException(status_code=404, detail="Client not found")

        # Get agent count
        agent_count_result = await session.execute(
            select(func.count(Agent.id)).where(Agent.client_id == client_id)
        )
        agent_count = agent_count_result.scalar() or 0

        # Get document counts
        doc_count_result = await session.execute(
            select(func.count(Document.id)).where(Document.client_id == client_id)
        )
        document_count = doc_count_result.scalar() or 0

        processed_doc_count_result = await session.execute(
            select(func.count(Document.id))
            .where(Document.client_id == client_id)
            .where(Document.is_processed == True)
        )
        processed_document_count = processed_doc_count_result.scalar() or 0

        return ClientDetailResponse(
            id=client.id,
            name=client.name,
            business_type=client.business_type,
            phone=client.phone,
            email=client.email,
            policies=client.policies,
            business_hours=client.business_hours,
            organization=client.organization,
            can_do=client.can_do,
            cannot_do=client.cannot_do,
            custom_instructions=client.custom_instructions,
            is_active=client.is_active,
            created_at=client.created_at.isoformat() if client.created_at else "",
            updated_at=client.updated_at.isoformat() if client.updated_at else None,
            agent_count=agent_count,
            document_count=document_count,
            processed_document_count=processed_document_count
        )

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error getting client {client_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=ClientResponse, status_code=201)
async def create_client(data: ClientCreate, session: AsyncSession = Depends(get_session)):
    """Create a new client."""
    try:
        # Convert organization to dict list
        org_data = None
        if data.organization:
            org_data = [member.dict() for member in data.organization]

        client = Client(
            name=data.name,
            business_type=data.business_type,
            phone=data.phone,
            email=data.email,
            policies=data.policies,
            business_hours=data.business_hours,
            organization=org_data,
            can_do=data.can_do,
            cannot_do=data.cannot_do,
            custom_instructions=data.custom_instructions
        )
        session.add(client)
        await session.commit()
        await session.refresh(client)

        log.info(f"Created client: {client.name} (ID: {client.id})")

        return ClientResponse(
            id=client.id,
            name=client.name,
            business_type=client.business_type,
            phone=client.phone,
            email=client.email,
            policies=client.policies,
            business_hours=client.business_hours,
            organization=client.organization,
            can_do=client.can_do,
            cannot_do=client.cannot_do,
            custom_instructions=client.custom_instructions,
            is_active=client.is_active,
            created_at=client.created_at.isoformat() if client.created_at else "",
            updated_at=client.updated_at.isoformat() if client.updated_at else None
        )

    except Exception as e:
        await session.rollback()
        log.error(f"Error creating client: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: int,
    data: ClientUpdate,
    session: AsyncSession = Depends(get_session)
):
    """Update an existing client."""
    try:
        result = await session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalars().first()

        if not client:
            raise HTTPException(status_code=404, detail="Client not found")

        # Update fields
        if data.name is not None:
            client.name = data.name
        if data.business_type is not None:
            client.business_type = data.business_type
        if data.phone is not None:
            client.phone = data.phone
        if data.email is not None:
            client.email = data.email
        if data.policies is not None:
            client.policies = data.policies
        if data.business_hours is not None:
            client.business_hours = data.business_hours
        if data.organization is not None:
            client.organization = [member.dict() for member in data.organization]
        if data.can_do is not None:
            client.can_do = data.can_do
        if data.cannot_do is not None:
            client.cannot_do = data.cannot_do
        if data.custom_instructions is not None:
            client.custom_instructions = data.custom_instructions
        if data.is_active is not None:
            client.is_active = data.is_active

        await session.commit()
        await session.refresh(client)

        log.info(f"Updated client: {client_id}")

        return ClientResponse(
            id=client.id,
            name=client.name,
            business_type=client.business_type,
            phone=client.phone,
            email=client.email,
            policies=client.policies,
            business_hours=client.business_hours,
            organization=client.organization,
            can_do=client.can_do,
            cannot_do=client.cannot_do,
            custom_instructions=client.custom_instructions,
            is_active=client.is_active,
            created_at=client.created_at.isoformat() if client.created_at else "",
            updated_at=client.updated_at.isoformat() if client.updated_at else None
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error updating client {client_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{client_id}", status_code=204)
async def delete_client(client_id: int, session: AsyncSession = Depends(get_session)):
    """Delete a client."""
    try:
        result = await session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalars().first()

        if not client:
            raise HTTPException(status_code=404, detail="Client not found")

        await session.delete(client)
        await session.commit()

        log.info(f"Deleted client: {client_id}")

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error deleting client {client_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{client_id}/generate-prompt")
async def generate_agent_prompt(
    client_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Generate a system prompt for an agent based on client knowledge base."""
    try:
        result = await session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalars().first()

        if not client:
            raise HTTPException(status_code=404, detail="Client not found")

        # Build system prompt from client data
        prompt_parts = [
            "Eres un asistente virtual profesional para el siguiente cliente:\n",
            f"**Cliente:** {client.name}"
        ]

        if client.business_type:
            prompt_parts.append(f"**Rubro:** {client.business_type}")

        if client.business_hours:
            prompt_parts.append(f"**Horario de atención:** {client.business_hours}")

        if client.policies:
            prompt_parts.append(f"\n**Políticas de la empresa:**\n{client.policies}")

        if client.can_do:
            prompt_parts.append(f"\n**Qué PUEDES hacer:**\n{client.can_do}")

        if client.cannot_do:
            prompt_parts.append(f"\n**Qué NO PUEDES hacer:**\n{client.cannot_do}")

        if client.organization:
            prompt_parts.append("\n**Organigrama:**")
            for member in client.organization:
                prompt_parts.append(
                    f"- {member['name']}: {member['role']} (Nivel {member['hierarchy']})"
                )

        if client.custom_instructions:
            prompt_parts.append(f"\n**Instrucciones adicionales:**\n{client.custom_instructions}")

        prompt = "\n".join(prompt_parts)

        return {"prompt": prompt}

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error generating prompt: {e}")
        raise HTTPException(status_code=500, detail=str(e))
