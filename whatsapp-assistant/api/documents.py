# api/documents.py
"""
Document upload and processing API endpoints.
"""
import os
import shutil
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import List, Optional

from storage.db import get_session
from storage.models import Document, Client, Chunk
from core.config import settings
from core.rag import rag_processor
from core.logger import log

router = APIRouter(prefix="/api/documents", tags=["documents"])


# Response models
class DocumentResponse(BaseModel):
    id: int
    client_id: int
    filename: str
    file_type: str
    file_size: int
    ocr_applied: bool
    is_processed: bool
    processing_status: str
    error_message: Optional[str]
    created_at: str

    class Config:
        from_attributes = True


class DocumentDetailResponse(DocumentResponse):
    chunk_count: int


async def process_document_background(document_id: int):
    """Background task to process document."""
    from storage.db import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        await rag_processor.process_document(session, document_id)


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    client_id: Optional[int] = None,
    is_processed: Optional[bool] = None,
    session: AsyncSession = Depends(get_session)
):
    """List all documents with optional filters."""
    try:
        query = select(Document)

        if client_id is not None:
            query = query.where(Document.client_id == client_id)

        if is_processed is not None:
            query = query.where(Document.is_processed == is_processed)

        result = await session.execute(query.order_by(Document.created_at.desc()))
        documents = result.scalars().all()

        return [
            DocumentResponse(
                id=doc.id,
                client_id=doc.client_id,
                filename=doc.filename,
                file_type=doc.file_type,
                file_size=doc.file_size,
                ocr_applied=doc.ocr_applied,
                is_processed=doc.is_processed,
                processing_status=doc.processing_status,
                error_message=doc.error_message,
                created_at=doc.created_at.isoformat() if doc.created_at else ""
            )
            for doc in documents
        ]

    except Exception as e:
        log.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(document_id: int, session: AsyncSession = Depends(get_session)):
    """Get document details."""
    try:
        result = await session.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalars().first()

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        # Count chunks
        chunk_result = await session.execute(
            select(Chunk).where(Chunk.document_id == document_id)
        )
        chunks = chunk_result.scalars().all()
        chunk_count = len(chunks)

        return DocumentDetailResponse(
            id=document.id,
            client_id=document.client_id,
            filename=document.filename,
            file_type=document.file_type,
            file_size=document.file_size,
            ocr_applied=document.ocr_applied,
            is_processed=document.is_processed,
            processing_status=document.processing_status,
            error_message=document.error_message,
            created_at=document.created_at.isoformat() if document.created_at else "",
            chunk_count=chunk_count
        )

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error getting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    client_id: int,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    session: AsyncSession = Depends(get_session)
):
    """
    Upload a document for a client.

    Supported file types: PDF, DOCX, TXT, CSV, images (PNG, JPG, JPEG)
    """
    try:
        # Verify client exists
        client_result = await session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = client_result.scalars().first()

        if not client:
            raise HTTPException(status_code=404, detail="Client not found")

        # Check file size
        file.file.seek(0, 2)  # Seek to end
        file_size = file.file.tell()
        file.file.seek(0)  # Reset

        if file_size > settings.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Max size: {settings.max_file_size / (1024*1024)}MB"
            )

        # Determine file type
        filename = file.filename.lower()
        if filename.endswith('.pdf'):
            file_type = 'pdf'
        elif filename.endswith('.docx'):
            file_type = 'docx'
        elif filename.endswith('.txt'):
            file_type = 'txt'
        elif filename.endswith('.csv'):
            file_type = 'csv'
        elif filename.endswith(('.png', '.jpg', '.jpeg')):
            file_type = 'image'
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")

        # Create upload directory if not exists
        upload_dir = Path(settings.upload_dir) / str(client_id)
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Save file
        file_path = upload_dir / file.filename
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Create document record
        document = Document(
            client_id=client_id,
            filename=file.filename,
            filepath=str(file_path),
            file_type=file_type,
            file_size=file_size,
            processing_status="pending"
        )
        session.add(document)
        await session.commit()
        await session.refresh(document)

        log.info(f"Document uploaded: {file.filename} for client {client_id}")

        # Schedule background processing
        if background_tasks:
            background_tasks.add_task(process_document_background, document.id)

        return DocumentResponse(
            id=document.id,
            client_id=document.client_id,
            filename=document.filename,
            file_type=document.file_type,
            file_size=document.file_size,
            ocr_applied=document.ocr_applied,
            is_processed=document.is_processed,
            processing_status=document.processing_status,
            error_message=document.error_message,
            created_at=document.created_at.isoformat() if document.created_at else ""
        )

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error uploading document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{document_id}/process")
async def process_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session)
):
    """Trigger document processing (extract, chunk, embed)."""
    try:
        result = await session.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalars().first()

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        if document.is_processed:
            return {"status": "already_processed", "message": "Document already processed"}

        # Schedule processing
        background_tasks.add_task(process_document_background, document_id)

        return {"status": "processing", "message": "Document processing started"}

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error processing document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: int, session: AsyncSession = Depends(get_session)):
    """Delete a document and its associated chunks."""
    try:
        result = await session.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalars().first()

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        # Delete file from disk
        try:
            if os.path.exists(document.filepath):
                os.remove(document.filepath)
        except Exception as e:
            log.warning(f"Could not delete file {document.filepath}: {e}")

        # Delete document record (chunks will cascade)
        await session.delete(document)
        await session.commit()

        log.info(f"Deleted document: {document_id}")

    except HTTPException:
        raise
    except Exception as e:
        await session.rollback()
        log.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/chunks")
async def get_document_chunks(
    document_id: int,
    limit: int = 100,
    offset: int = 0,
    session: AsyncSession = Depends(get_session)
):
    """Get chunks for a document."""
    try:
        result = await session.execute(
            select(Chunk)
            .where(Chunk.document_id == document_id)
            .order_by(Chunk.chunk_index)
            .offset(offset)
            .limit(limit)
        )
        chunks = result.scalars().all()

        return {
            "document_id": document_id,
            "chunks": [
                {
                    "id": chunk.id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "token_count": chunk.token_count,
                    "has_embedding": bool(chunk.embedding)
                }
                for chunk in chunks
            ]
        }

    except Exception as e:
        log.error(f"Error getting chunks for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
