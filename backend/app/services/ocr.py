"""
OCR Service - Optical Character Recognition for Documents
Stage 2: Essential Agents
"""
from typing import Dict, Any, Optional, List
from pathlib import Path
import structlog
import base64
import io

from app.core.config import settings

logger = structlog.get_logger()


class OCRResult:
    """Result from OCR processing."""
    
    def __init__(
        self,
        text: str,
        confidence: float,
        pages: List[Dict[str, Any]] = None,
        bounding_boxes: List[Dict] = None
    ):
        self.text = text
        self.confidence = confidence
        self.pages = pages or []
        self.bounding_boxes = bounding_boxes or []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "confidence": self.confidence,
            "page_count": len(self.pages),
            "pages": self.pages
        }


class OCRService:
    """
    OCR service for extracting text from documents.
    Supports multiple OCR providers (Tesseract, AWS Textract, Azure Document AI).
    """
    
    def __init__(self, provider: str = None):
        self.provider = provider or settings.ocr_provider
        self.logger = logger.bind(service="ocr", provider=self.provider)
    
    async def extract_text(self, document_path: str) -> OCRResult:
        """
        Extract text from a document using configured OCR provider.
        
        Args:
            document_path: Path to the document file
            
        Returns:
            OCRResult with extracted text and metadata
        """
        self.logger.info("extracting_text", document_path=document_path)
        
        try:
            if self.provider == "tesseract":
                return await self._extract_with_tesseract(document_path)
            elif self.provider == "openai":
                return await self._extract_with_openai(document_path)
            else:
                return await self._extract_with_tesseract(document_path)
                
        except Exception as e:
            self.logger.error("ocr_extraction_failed", error=str(e))
            raise
    
    async def extract_text_from_bytes(self, file_bytes: bytes, file_type: str) -> OCRResult:
        """Extract text from file bytes."""
        import tempfile
        import os
        
        # Write to temp file
        suffix = f".{file_type}"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name
        
        try:
            result = await self.extract_text(tmp_path)
            return result
        finally:
            os.unlink(tmp_path)
    
    async def _extract_with_tesseract(self, document_path: str) -> OCRResult:
        """Extract text using Tesseract OCR."""
        try:
            import pytesseract
            from PIL import Image
            from pdf2image import convert_from_path
        except ImportError:
            self.logger.warning("tesseract_not_available", message="Using fallback text extraction")
            return await self._extract_text_fallback(document_path)
        
        pages = []
        all_text = []
        total_confidence = 0
        
        path = Path(document_path)
        
        if path.suffix.lower() == ".pdf":
            # Convert PDF to images
            try:
                images = convert_from_path(document_path)
            except Exception:
                # Fallback for PDFs without poppler
                return await self._extract_text_fallback(document_path)
                
            for i, image in enumerate(images):
                # Get detailed OCR data
                data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
                
                # Extract text
                page_text = pytesseract.image_to_string(image)
                all_text.append(page_text)
                
                # Calculate confidence
                confidences = [int(c) for c in data['conf'] if c != '-1']
                page_confidence = sum(confidences) / len(confidences) if confidences else 0
                total_confidence += page_confidence
                
                pages.append({
                    "page_number": i + 1,
                    "text": page_text,
                    "confidence": page_confidence / 100
                })
        else:
            # Process image directly
            image = Image.open(document_path)
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            page_text = pytesseract.image_to_string(image)
            all_text.append(page_text)
            
            confidences = [int(c) for c in data['conf'] if c != '-1']
            page_confidence = sum(confidences) / len(confidences) if confidences else 0
            total_confidence = page_confidence
            
            pages.append({
                "page_number": 1,
                "text": page_text,
                "confidence": page_confidence / 100
            })
        
        avg_confidence = (total_confidence / len(pages)) / 100 if pages else 0
        
        return OCRResult(
            text="\n\n".join(all_text),
            confidence=avg_confidence,
            pages=pages
        )
    
    async def _extract_with_openai(self, document_path: str) -> OCRResult:
        """Extract text using OpenAI Vision API."""
        from openai import OpenAI
        from PIL import Image
        
        client = OpenAI(api_key=settings.openai_api_key)
        
        path = Path(document_path)
        
        # Convert to base64
        with open(document_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode()
        
        # Determine media type
        suffix = path.suffix.lower()
        media_types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp"
        }
        media_type = media_types.get(suffix, "image/png")
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": """Extract ALL text from this document image. 
                            Preserve the structure and layout as much as possible.
                            Include all numbers, dates, and special characters exactly as they appear."""
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{media_type};base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=4096
        )
        
        extracted_text = response.choices[0].message.content
        
        return OCRResult(
            text=extracted_text,
            confidence=0.95,  # OpenAI Vision is generally high quality
            pages=[{"page_number": 1, "text": extracted_text, "confidence": 0.95}]
        )
    
    async def _extract_text_fallback(self, document_path: str) -> OCRResult:
        """Fallback text extraction for PDFs without OCR."""
        path = Path(document_path)
        
        if path.suffix.lower() == ".pdf":
            try:
                from PyPDF2 import PdfReader
                reader = PdfReader(document_path)
                all_text = []
                pages = []
                
                for i, page in enumerate(reader.pages):
                    page_text = page.extract_text() or ""
                    all_text.append(page_text)
                    pages.append({
                        "page_number": i + 1,
                        "text": page_text,
                        "confidence": 0.8 if page_text else 0
                    })
                
                return OCRResult(
                    text="\n\n".join(all_text),
                    confidence=0.8,
                    pages=pages
                )
            except Exception as e:
                self.logger.error("pdf_extraction_failed", error=str(e))
        
        return OCRResult(text="", confidence=0, pages=[])
    
    async def _extract_with_textract(self, document_path: str) -> OCRResult:
        """Extract text using AWS Textract."""
        try:
            import boto3
            from pathlib import Path
            
            # Read file
            path = Path(document_path)
            with open(path, 'rb') as f:
                file_bytes = f.read()
            
            # Create Textract client
            client = boto3.client(
                'textract',
                region_name=getattr(settings, 'aws_region', 'us-east-1'),
                aws_access_key_id=getattr(settings, 'aws_access_key_id', ''),
                aws_secret_access_key=getattr(settings, 'aws_secret_access_key', '')
            )
            
            # Call Textract
            response = client.detect_document_text(
                Document={'Bytes': file_bytes}
            )
            
            # Process response
            text_blocks = []
            total_confidence = 0
            block_count = 0
            
            for block in response.get('Blocks', []):
                if block.get('BlockType') == 'LINE':
                    text_blocks.append(block.get('Text', ''))
                    if 'Confidence' in block:
                        total_confidence += block['Confidence']
                        block_count += 1
            
            full_text = '\n'.join(text_blocks)
            avg_confidence = (total_confidence / block_count / 100) if block_count else 0
            
            return OCRResult(
                text=full_text,
                confidence=avg_confidence,
                pages=[{'page_number': 1, 'text': full_text, 'confidence': avg_confidence}]
            )
            
        except Exception as e:
            self.logger.error("textract_extraction_failed", error=str(e))
            # Fall back to tesseract
            return await self._extract_with_tesseract(document_path)
    
    def extract_structured_data(self, text: str) -> Dict[str, Any]:
        """Extract structured data from OCR text using patterns."""
        import re
        
        structured = {}
        
        # Extract dates
        date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
            r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',
            r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}',
        ]
        dates = []
        for pattern in date_patterns:
            dates.extend(re.findall(pattern, text, re.IGNORECASE))
        if dates:
            structured['dates'] = list(set(dates))
        
        # Extract amounts/prices
        amount_pattern = r'\$[\d,]+\.?\d{0,2}'
        amounts = re.findall(amount_pattern, text)
        if amounts:
            structured['amounts'] = list(set(amounts))
            # Parse amounts to floats
            parsed_amounts = []
            for a in amounts:
                try:
                    parsed_amounts.append(float(a.replace('$', '').replace(',', '')))
                except ValueError:
                    pass
            if parsed_amounts:
                structured['total_amount'] = max(parsed_amounts)
        
        # Extract invoice numbers
        invoice_patterns = [
            r'(?:Invoice|INV|Inv)[\s#:]*([A-Z0-9-]+)',
            r'Invoice\s*(?:No|Number|#)?[:\s]*([A-Z0-9-]+)',
        ]
        for pattern in invoice_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                structured['invoice_number'] = matches[0]
                break
        
        # Extract PO numbers
        po_patterns = [
            r'(?:PO|P\.O\.|Purchase\s*Order)[\s#:]*([A-Z0-9-]+)',
        ]
        for pattern in po_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                structured['po_number'] = matches[0]
                break
        
        # Extract email addresses
        email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        emails = re.findall(email_pattern, text)
        if emails:
            structured['emails'] = list(set(emails))
        
        # Extract phone numbers
        phone_pattern = r'(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'
        phones = re.findall(phone_pattern, text)
        if phones:
            structured['phone_numbers'] = list(set(phones))
        
        # Extract tax amounts
        tax_patterns = [
            r'(?:Tax|VAT|GST)[\s:]*\$?([\d,]+\.?\d{0,2})',
        ]
        for pattern in tax_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                try:
                    structured['tax_amount'] = float(matches[0].replace(',', ''))
                except ValueError:
                    pass
                break
        
        return structured
    
    async def extract_invoice_data(self, document_path: str) -> Dict[str, Any]:
        """Extract structured invoice data from a document."""
        result = await self.extract_text(document_path)
        
        invoice_data = {
            "raw_text": result.text,
            "confidence": result.confidence,
            "page_count": len(result.pages),
            "fields": self.extract_structured_data(result.text)
        }
        
        return invoice_data
    
    async def extract_receipt_data(self, document_path: str) -> Dict[str, Any]:
        """Extract structured receipt data from an image."""
        result = await self.extract_text(document_path)
        
        structured = self.extract_structured_data(result.text)
        
        return {
            "raw_text": result.text,
            "confidence": result.confidence,
            "merchant": self._extract_merchant(result.text),
            "amounts": structured.get('amounts', []),
            "total": structured.get('total_amount'),
            "dates": structured.get('dates', []),
        }
    
    def _extract_merchant(self, text: str) -> Optional[str]:
        """Try to extract merchant name from receipt text."""
        # Usually the merchant name is on the first few lines
        lines = text.strip().split('\n')[:5]
        for line in lines:
            line = line.strip()
            # Skip empty lines and lines that look like addresses/dates
            if line and len(line) > 3 and not any(c.isdigit() for c in line[:3]):
                return line
        return None


# Global OCR service instance
ocr_service = OCRService()


# Convenience functions
async def extract_text(document_path: str, provider: str = None) -> OCRResult:
    """Extract text from a document."""
    service = OCRService(provider) if provider else ocr_service
    return await service.extract_text(document_path)


async def extract_invoice(document_path: str) -> Dict[str, Any]:
    """Extract invoice data from a document."""
    return await ocr_service.extract_invoice_data(document_path)


async def extract_receipt(document_path: str) -> Dict[str, Any]:
    """Extract receipt data from an image."""
    return await ocr_service.extract_receipt_data(document_path)

