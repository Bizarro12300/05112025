# core/rag.py
"""
RAG (Retrieval Augmented Generation) module for document processing and retrieval.
"""
import os
import json
import math
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.logger import log
from core.config import settings
from core.ocr import ocr_processor
from storage.models import Document, Chunk, Client
import httpx


class RAGProcessor:
    """RAG processor for document ingestion, embedding, and retrieval."""

    def __init__(self):
        """Initialize RAG processor."""
        self.ollama_url = settings.ollama_base_url
        self.embed_model = settings.embed_model
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap

    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for text using Ollama.

        Args:
            text: Text to embed

        Returns:
            Embedding vector as list of floats
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.ollama_url}/api/embeddings",
                    json={
                        "model": self.embed_model,
                        "prompt": text
                    }
                )
                response.raise_for_status()
                data = response.json()
                return data.get("embedding", [])

        except Exception as e:
            log.error(f"Embedding generation error: {e}")
            raise

    def chunk_text(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        """
        Split text into overlapping chunks.

        Args:
            text: Text to chunk
            chunk_size: Maximum tokens per chunk (default from settings)
            overlap: Token overlap between chunks (default from settings)

        Returns:
            List of text chunks
        """
        chunk_size = chunk_size or self.chunk_size
        overlap = overlap or self.chunk_overlap

        # Simple word-based chunking (approximate tokens)
        words = text.split()
        chunks = []

        i = 0
        while i < len(words):
            chunk_words = words[i:i + chunk_size]
            chunk = " ".join(chunk_words)
            chunks.append(chunk)

            # Move forward with overlap
            i += chunk_size - overlap

        log.info(f"Created {len(chunks)} chunks from text ({len(words)} words)")
        return chunks

    def extract_text_from_file(self, filepath: str, file_type: str) -> Tuple[str, bool]:
        """
        Extract text from document file.

        Args:
            filepath: Path to file
            file_type: Type of file (pdf, docx, txt, image)

        Returns:
            Tuple of (extracted_text, ocr_applied)
        """
        ocr_applied = False

        try:
            if file_type == 'txt':
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read(), False

            elif file_type == 'pdf':
                # Try direct text extraction first
                try:
                    import PyPDF2
                    text_parts = []

                    with open(filepath, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        for page in reader.pages:
                            text_parts.append(page.extract_text())

                    text = "\n".join(text_parts)

                    # Check if extraction was successful
                    if len(text.split()) < 50:
                        # Likely scanned PDF, use OCR
                        log.info("PDF has little text, applying OCR")
                        text = ocr_processor.extract_text_from_pdf_with_ocr(filepath)
                        text = ocr_processor.clean_ocr_text(text)
                        ocr_applied = True

                    return text, ocr_applied

                except Exception as e:
                    log.warning(f"PyPDF2 extraction failed, trying OCR: {e}")
                    text = ocr_processor.extract_text_from_pdf_with_ocr(filepath)
                    text = ocr_processor.clean_ocr_text(text)
                    return text, True

            elif file_type == 'docx':
                try:
                    import docx
                    doc = docx.Document(filepath)
                    text = "\n".join([para.text for para in doc.paragraphs])
                    return text, False
                except Exception as e:
                    log.error(f"DOCX extraction error: {e}")
                    return "", False

            elif file_type in ['png', 'jpg', 'jpeg', 'image']:
                # Direct OCR on image
                text = ocr_processor.extract_text_from_image(filepath)
                text = ocr_processor.clean_ocr_text(text)
                return text, True

            else:
                log.warning(f"Unsupported file type: {file_type}")
                return "", False

        except Exception as e:
            log.error(f"Text extraction error: {e}")
            return "", ocr_applied

    async def process_document(
        self,
        session: AsyncSession,
        document_id: int
    ) -> bool:
        """
        Process a document: extract text, chunk, generate embeddings, and store.

        Args:
            session: Database session
            document_id: ID of document to process

        Returns:
            True if successful, False otherwise
        """
        try:
            # Get document from database
            result = await session.execute(
                select(Document).where(Document.id == document_id)
            )
            document = result.scalars().first()

            if not document:
                log.error(f"Document {document_id} not found")
                return False

            # Update status
            document.processing_status = "processing"
            await session.commit()

            log.info(f"Processing document: {document.filename}")

            # Extract text
            text, ocr_applied = self.extract_text_from_file(
                document.filepath,
                document.file_type
            )

            if not text or len(text.strip()) < 10:
                document.processing_status = "failed"
                document.error_message = "No text could be extracted from document"
                await session.commit()
                log.warning(f"No text extracted from {document.filename}")
                return False

            document.ocr_applied = ocr_applied

            # Chunk text
            chunks = self.chunk_text(text)

            if not chunks:
                document.processing_status = "failed"
                document.error_message = "Failed to chunk document"
                await session.commit()
                return False

            # Generate embeddings and store chunks
            for i, chunk_text in enumerate(chunks):
                try:
                    # Generate embedding
                    embedding = await self.generate_embedding(chunk_text)

                    # Create chunk record
                    chunk = Chunk(
                        document_id=document.id,
                        content=chunk_text,
                        chunk_index=i,
                        token_count=len(chunk_text.split()),
                        embedding=embedding,  # Stored as JSON
                        metadata={"page": None}  # Can be enhanced
                    )
                    session.add(chunk)

                    if (i + 1) % 10 == 0:
                        log.info(f"Processed {i + 1}/{len(chunks)} chunks")

                except Exception as e:
                    log.error(f"Error processing chunk {i}: {e}")
                    continue

            # Update document status
            document.is_processed = True
            document.processing_status = "completed"
            await session.commit()

            log.info(f"Document processed successfully: {document.filename} ({len(chunks)} chunks)")
            return True

        except Exception as e:
            log.error(f"Document processing error: {e}", exc_info=True)
            try:
                document.processing_status = "failed"
                document.error_message = str(e)
                await session.commit()
            except:
                pass
            return False

    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors.

        Args:
            vec1: First vector
            vec2: Second vector

        Returns:
            Cosine similarity score (0-1)
        """
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(b * b for b in vec2))

        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0

        return dot_product / (magnitude1 * magnitude2)

    async def retrieve_relevant_chunks(
        self,
        session: AsyncSession,
        query: str,
        client_id: int,
        top_k: int = None
    ) -> List[Dict]:
        """
        Retrieve most relevant document chunks for a query.

        Args:
            session: Database session
            query: Search query
            client_id: Client ID to filter documents
            top_k: Number of top results to return (default from settings)

        Returns:
            List of relevant chunks with metadata
        """
        top_k = top_k or settings.max_context_docs

        try:
            # Generate query embedding
            query_embedding = await self.generate_embedding(query)

            # Get all chunks for client's documents
            result = await session.execute(
                select(Chunk, Document)
                .join(Document)
                .where(Document.client_id == client_id)
                .where(Document.is_processed == True)
            )
            chunk_docs = result.all()

            if not chunk_docs:
                log.info(f"No processed documents found for client {client_id}")
                return []

            # Calculate similarities
            scored_chunks = []
            for chunk, document in chunk_docs:
                if chunk.embedding:
                    similarity = self.cosine_similarity(query_embedding, chunk.embedding)
                    scored_chunks.append({
                        "chunk": chunk,
                        "document": document,
                        "score": similarity
                    })

            # Sort by similarity and get top K
            scored_chunks.sort(key=lambda x: x["score"], reverse=True)
            top_chunks = scored_chunks[:top_k]

            # Format results
            results = []
            for item in top_chunks:
                chunk = item["chunk"]
                document = item["document"]
                results.append({
                    "content": chunk.content,
                    "score": item["score"],
                    "document_name": document.filename,
                    "document_id": document.id,
                    "chunk_index": chunk.chunk_index
                })

            log.info(f"Retrieved {len(results)} relevant chunks for query")
            return results

        except Exception as e:
            log.error(f"Retrieval error: {e}")
            return []

    def format_rag_context(self, chunks: List[Dict]) -> str:
        """
        Format retrieved chunks into context string for LLM.

        Args:
            chunks: List of chunk dictionaries

        Returns:
            Formatted context string
        """
        if not chunks:
            return ""

        context_parts = ["**Información relevante de la base de conocimientos:**\n"]

        for i, chunk in enumerate(chunks, 1):
            context_parts.append(
                f"\n[{i}] {chunk['document_name']} (relevancia: {chunk['score']:.2f})"
            )
            context_parts.append(f"{chunk['content']}\n")

        return "\n".join(context_parts)


# Global RAG processor instance
rag_processor = RAGProcessor()
