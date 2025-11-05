# tools/rag_tools.py
"""
RAG tools for document retrieval and ingestion.
"""
from typing import Optional
from core.logger import log
from core.rag import rag_processor


async def rag_retrieve(query: str, client_id: int, session, top_k: Optional[int] = None) -> str:
    """
    Retrieve relevant information from knowledge base.

    This tool searches through the client's document knowledge base
    and returns relevant information based on the query.

    Args:
        query: Search query text
        client_id: Client ID to search documents for
        session: Database session (injected by router)
        top_k: Number of top results to return (optional)

    Returns:
        Formatted context with relevant document chunks
    """
    try:
        log.info(f"RAG retrieve: query='{query[:50]}...', client_id={client_id}")

        # Retrieve relevant chunks
        chunks = await rag_processor.retrieve_relevant_chunks(
            session=session,
            query=query,
            client_id=client_id,
            top_k=top_k
        )

        if not chunks:
            return "No encontré información relevante en la base de conocimientos para responder tu consulta."

        # Format context
        context = rag_processor.format_rag_context(chunks)
        return context

    except Exception as e:
        log.error(f"RAG retrieve error: {e}")
        return f"Error al buscar en la base de conocimientos: {e}"


async def rag_ingest(document_id: int, session) -> str:
    """
    Process and ingest a document into the knowledge base.

    This tool processes a document (extract text, chunk, generate embeddings)
    and makes it available for retrieval.

    Args:
        document_id: ID of document to process
        session: Database session (injected by router)

    Returns:
        Status message
    """
    try:
        log.info(f"RAG ingest: document_id={document_id}")

        success = await rag_processor.process_document(
            session=session,
            document_id=document_id
        )

        if success:
            return f"Documento {document_id} procesado e indexado exitosamente."
        else:
            return f"Error al procesar documento {document_id}."

    except Exception as e:
        log.error(f"RAG ingest error: {e}")
        return f"Error al indexar documento: {e}"
