# core/ocr.py
"""
OCR processing module using PaddleOCR for document text extraction.
"""
import io
import re
from typing import Optional, List, Tuple
from pathlib import Path
from core.logger import log
from core.config import settings

try:
    from paddleocr import PaddleOCR
    from pdf2image import convert_from_path
    from PIL import Image
    PADDLE_AVAILABLE = True
except ImportError:
    PADDLE_AVAILABLE = False
    log.warning("PaddleOCR or pdf2image not installed. OCR functionality will be limited.")


class OCRProcessor:
    """OCR processor using PaddleOCR for text extraction from images and PDFs."""

    def __init__(self):
        """Initialize OCR processor."""
        self.ocr = None
        if PADDLE_AVAILABLE:
            try:
                # Initialize PaddleOCR with specified languages
                langs = settings.paddle_langs.split('+')
                self.ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=langs[0] if langs else 'es',
                    show_log=False
                )
                log.info(f"PaddleOCR initialized with languages: {settings.paddle_langs}")
            except Exception as e:
                log.error(f"Failed to initialize PaddleOCR: {e}")
                self.ocr = None

    def extract_text_from_image(self, image_path: str) -> str:
        """
        Extract text from an image file using OCR.

        Args:
            image_path: Path to image file

        Returns:
            Extracted text
        """
        if not self.ocr:
            raise RuntimeError("OCR engine not available")

        try:
            result = self.ocr.ocr(image_path, cls=True)

            if not result or not result[0]:
                return ""

            # Extract text from OCR result
            texts = []
            for line in result[0]:
                if line and len(line) >= 2:
                    text = line[1][0] if isinstance(line[1], (list, tuple)) else line[1]
                    texts.append(text)

            full_text = "\n".join(texts)
            log.info(f"Extracted {len(texts)} lines from image")
            return full_text

        except Exception as e:
            log.error(f"OCR error on image {image_path}: {e}")
            return ""

    def extract_text_from_pdf_with_ocr(self, pdf_path: str) -> str:
        """
        Extract text from PDF using OCR (for scanned PDFs without text layer).

        Args:
            pdf_path: Path to PDF file

        Returns:
            Extracted text from all pages
        """
        if not PADDLE_AVAILABLE:
            raise RuntimeError("pdf2image not available for PDF OCR")

        try:
            # Convert PDF pages to images
            log.info(f"Converting PDF to images: {pdf_path}")
            images = convert_from_path(
                pdf_path,
                dpi=settings.pdf_to_image_dpi,
                fmt='jpeg'
            )

            all_text = []
            for i, image in enumerate(images):
                log.info(f"Processing page {i + 1}/{len(images)}")

                # Save temp image
                temp_image_path = f"/tmp/pdf_page_{i}.jpg"
                image.save(temp_image_path, 'JPEG')

                # Extract text from image
                page_text = self.extract_text_from_image(temp_image_path)

                if page_text:
                    all_text.append(f"--- Page {i + 1} ---\n{page_text}")

            combined_text = "\n\n".join(all_text)
            log.info(f"OCR completed: extracted text from {len(images)} pages")
            return combined_text

        except Exception as e:
            log.error(f"PDF OCR error: {e}")
            return ""

    def clean_ocr_text(self, text: str) -> str:
        """
        Clean and normalize OCR-extracted text.

        Args:
            text: Raw OCR text

        Returns:
            Cleaned text
        """
        if not text:
            return ""

        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)

        # Remove line breaks within sentences
        text = re.sub(r'(?<=[a-zá-ú])\n(?=[a-zá-ú])', ' ', text)

        # Normalize line breaks
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Remove common OCR artifacts
        text = re.sub(r'[|¦]', '', text)

        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")

        return text.strip()

    def is_pdf_scanned(self, pdf_path: str) -> bool:
        """
        Check if PDF is scanned (no text layer) by attempting to extract text.

        Args:
            pdf_path: Path to PDF file

        Returns:
            True if PDF appears to be scanned (no extractable text)
        """
        try:
            import PyPDF2

            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)

                # Check first few pages
                pages_to_check = min(3, len(reader.pages))
                total_text = ""

                for i in range(pages_to_check):
                    page = reader.pages[i]
                    text = page.extract_text()
                    total_text += text

                # If very little text extracted, likely scanned
                word_count = len(total_text.split())
                is_scanned = word_count < 50  # Threshold

                log.info(f"PDF scan check: {word_count} words found, scanned={is_scanned}")
                return is_scanned

        except Exception as e:
            log.warning(f"Could not check if PDF is scanned: {e}")
            # Default to attempting OCR
            return True


# Global OCR processor instance
ocr_processor = OCRProcessor()
