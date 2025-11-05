# core/router.py
"""
Conversation routing and processing logic with multi-agent support.
"""
from typing import Optional, List, Dict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from storage.models import Conversation, Message, Agent, Permission
from core.config import settings
from core.logger import log
from core.llm import llm_client
from core.audio import audio_processor
from core.toolcall import try_parse_tool_call, extract_audio_marker
from tools.registry import tool_registry


async def get_or_create_conversation(
    session: AsyncSession,
    user_id: str
) -> Conversation:
    """
    Get active conversation for user or create new one.

    Args:
        session: Database session
        user_id: User identifier (phone number)

    Returns:
        Conversation object
    """
    # Try to find active conversation
    result = await session.execute(
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .where(Conversation.is_active == True)
        .order_by(Conversation.updated_at.desc())
    )
    conversation = result.scalars().first()

    if not conversation:
        # Create new conversation
        conversation = Conversation(user_id=user_id, is_active=True)
        session.add(conversation)
        await session.commit()
        await session.refresh(conversation)
        log.info(f"Created new conversation for user {user_id}: {conversation.id}")
    else:
        log.info(f"Using existing conversation {conversation.id} for user {user_id}")

    return conversation


async def get_conversation_history(
    session: AsyncSession,
    conversation_id: int,
    limit: int = 10
) -> List[Dict[str, str]]:
    """
    Get recent conversation history.

    Args:
        session: Database session
        conversation_id: Conversation ID
        limit: Maximum number of messages to retrieve

    Returns:
        List of message dicts with 'role' and 'content'
    """
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    messages = result.scalars().all()

    # Reverse to get chronological order
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in reversed(messages)
    ]

    log.debug(f"Retrieved {len(history)} messages from history")
    return history


async def save_message(
    session: AsyncSession,
    conversation_id: int,
    role: str,
    content: str,
    tool_calls: Optional[Dict] = None
):
    """
    Save message to database.

    Args:
        session: Database session
        conversation_id: Conversation ID
        role: Message role (user, assistant, system)
        content: Message content
        tool_calls: Tool call metadata (optional)
    """
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        tool_calls=tool_calls
    )
    session.add(message)
    await session.commit()
    log.debug(f"Saved {role} message to conversation {conversation_id}")


async def get_agent_for_user(
    session: AsyncSession,
    user_id: str
) -> Optional[Agent]:
    """
    Get the active agent for a user.
    For now, returns the first active agent.
    In production, you might implement agent routing logic.

    Args:
        session: Database session
        user_id: User identifier

    Returns:
        Agent object or None
    """
    result = await session.execute(
        select(Agent)
        .where(Agent.is_active == True)
        .order_by(Agent.created_at.desc())
        .limit(1)
    )
    return result.scalars().first()


async def check_agent_permission(
    session: AsyncSession,
    agent_id: int,
    tool_name: str
) -> bool:
    """
    Check if agent has permission to use a tool.

    Args:
        session: Database session
        agent_id: Agent ID
        tool_name: Tool name to check

    Returns:
        True if permitted, False otherwise
    """
    result = await session.execute(
        select(Permission)
        .where(Permission.agent_id == agent_id)
        .where(Permission.tool_name == tool_name)
        .where(Permission.is_enabled == True)
    )
    permission = result.scalars().first()
    return permission is not None


async def process_incoming(
    session: AsyncSession,
    user_id: str,
    text: Optional[str] = None,
    audio_bytes: Optional[bytes] = None,
    system_prompt: str = "",
    agent_id: Optional[int] = None,
) -> Dict[str, any]:
    """
    Process incoming message from user with multi-agent support.

    Args:
        session: Database session
        user_id: User identifier
        text: Text message (optional)
        audio_bytes: Audio message bytes (optional)
        system_prompt: System prompt for LLM (fallback if no agent)
        agent_id: Specific agent ID (optional)

    Returns:
        Dict with response type and content:
        - {"type": "text", "content": str}
        - {"type": "audio", "content": str, "text": str}
        - {"type": "error", "content": str}
    """
    try:
        # Get agent (either specified or auto-select)
        agent = None
        if agent_id:
            result = await session.execute(
                select(Agent).where(Agent.id == agent_id)
            )
            agent = result.scalars().first()
        else:
            agent = await get_agent_for_user(session, user_id)

        # Use agent's system prompt if available
        if agent and agent.system_prompt:
            system_prompt = agent.system_prompt
            log.info(f"Using agent: {agent.name} (ID: {agent.id})")

        # Get or create conversation
        conversation = await get_or_create_conversation(session, user_id)

        # Link conversation to agent if not already linked
        if agent and not conversation.agent_id:
            conversation.agent_id = agent.id
            await session.commit()

        # Process audio if present
        if audio_bytes and not text:
            log.info("Processing audio message")
            try:
                text = audio_processor.stt_transcribe(audio_bytes)
                if not text or not text.strip():
                    return {"type": "error", "content": "No pude entender el audio. Por favor intenta de nuevo."}
            except Exception as e:
                log.error(f"STT error: {e}")
                return {"type": "error", "content": "Error al procesar el audio."}

        if not text:
            return {"type": "error", "content": "No recibí ningún mensaje."}

        # Truncate text if too long
        text = text[:2000]

        # Save user message
        await save_message(session, conversation.id, "user", text)

        # Get conversation history
        history = await get_conversation_history(
            session,
            conversation.id,
            limit=settings.max_history_messages
        )

        # Build messages for LLM
        messages = []

        # Add system prompt
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Add history (excluding current message)
        messages.extend(history[:-1] if len(history) > 0 else [])

        # Add current user message
        messages.append({"role": "user", "content": text})

        # Call LLM
        log.info(f"Calling LLM with {len(messages)} messages")
        response_text = await llm_client.chat_completion(messages)

        # Check if response is a tool call
        tool_call = try_parse_tool_call(response_text)

        if tool_call:
            # Execute tool
            tool_name = tool_call["tool"]
            tool_args = tool_call["args"]

            # Check permissions if agent is set
            if agent:
                has_permission = await check_agent_permission(session, agent.id, tool_name)
                if not has_permission:
                    error_msg = f"No tengo permiso para usar la herramienta: {tool_name}"
                    log.warning(f"Agent {agent.id} denied access to tool {tool_name}")
                    await save_message(session, conversation.id, "assistant", error_msg)
                    return {"type": "error", "content": error_msg}

            try:
                # Inject session and client_id for RAG tools
                if tool_name in ["rag.retrieve", "rag.ingest"]:
                    tool_args["session"] = session
                    if agent and agent.client_id:
                        tool_args["client_id"] = agent.client_id

                tool_result = await tool_registry.execute(tool_name, tool_args)

                # Save assistant tool call and result
                await save_message(
                    session,
                    conversation.id,
                    "assistant",
                    response_text,
                    tool_calls={"tool": tool_name, "args": tool_args}
                )
                await save_message(session, conversation.id, "assistant", tool_result)

                return {"type": "text", "content": tool_result}

            except Exception as e:
                error_msg = f"Error ejecutando herramienta: {e}"
                log.error(error_msg)
                await save_message(session, conversation.id, "assistant", error_msg)
                return {"type": "error", "content": error_msg}

        # Check if response has audio marker
        audio_text = extract_audio_marker(response_text)
        if audio_text:
            await save_message(session, conversation.id, "assistant", response_text)
            return {"type": "audio", "content": audio_text, "text": audio_text}

        # Regular text response
        await save_message(session, conversation.id, "assistant", response_text)
        return {"type": "text", "content": response_text}

    except Exception as e:
        log.error(f"Error processing message: {e}")
        return {"type": "error", "content": "Error interno del servidor."}


# Special tool for audio output
async def output_audio(text: str) -> str:
    """
    Tool to indicate audio output should be generated.
    Returns marker for audio processing.
    """
    return f"AUDIO:{text}"
