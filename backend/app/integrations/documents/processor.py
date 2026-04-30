"""
Universal Document Processor
Automatic document classification, OCR, and data extraction.
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from enum import Enum
import structlog
import uuid

from app.services.ocr import OCRService, OCRResult
from app.services.extraction import ExtractionService
from app.core.config import settings

logger = structlog.get_logger()


class DocumentType(str, Enum):
    """Supported document types."""
    INVOICE = "invoice"
    RECEIPT = "receipt"
    BANK_STATEMENT = "bank_statement"
    CONTRACT = "contract"
    PURCHASE_ORDER = "purchase_order"
    TAX_FORM = "tax_form"
    PAYSLIP = "payslip"
    EXPENSE_REPORT = "expense_report"
    UNKNOWN = "unknown"


class ProcessingStatus(str, Enum):
    """Document processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


@dataclass
class ProcessingResult:
    """Result of document processing."""
    document_id: str
    document_type: DocumentType
    confidence: float
    extracted_data: Dict[str, Any]
    raw_text: str = ""
    page_count: int = 1
    status: ProcessingStatus = ProcessingStatus.COMPLETED
    review_reasons: List[str] = field(default_factory=list)
    processing_time_ms: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "document_type": self.document_type.value,
            "confidence": self.confidence,
            "extracted_data": self.extracted_data,
            "raw_text": self.raw_text[:500] + "..." if len(self.raw_text) > 500 else self.raw_text,
            "page_count": self.page_count,
            "status": self.status.value,
            "review_reasons": self.review_reasons,
            "processing_time_ms": self.processing_time_ms,
            "created_at": self.created_at.isoformat(),
        }


class DocumentClassifier:
    """Classify documents by type using text patterns and ML."""
    
    # Keyword patterns for classification
    PATTERNS = {
        DocumentType.INVOICE: [
            "invoice", "inv #", "invoice number", "invoice date",
            "bill to", "ship to", "due date", "payment terms",
            "subtotal", "total due", "amount due"
        ],
        DocumentType.RECEIPT: [
            "receipt", "order #", "transaction", "payment received",
            "thank you for your purchase", "cash", "credit card",
            "change due", "store #"
        ],
        DocumentType.BANK_STATEMENT: [
            "bank statement", "account statement", "account number",
            "beginning balance", "ending balance", "deposits",
            "withdrawals", "transaction history"
        ],
        DocumentType.CONTRACT: [
            "agreement", "contract", "parties", "whereas",
            "terms and conditions", "obligations", "signatures",
            "effective date", "termination"
        ],
        DocumentType.PURCHASE_ORDER: [
            "purchase order", "p.o.", "po number", "requisition",
            "ship date", "order date", "vendor"
        ],
        DocumentType.TAX_FORM: [
            "tax return", "w-2", "1099", "tax year",
            "social security", "federal tax", "state tax",
            "irs", "form 1040"
        ],
        DocumentType.PAYSLIP: [
            "pay stub", "payslip", "earnings statement",
            "gross pay", "net pay", "deductions",
            "pay period", "ytd"
        ],
        DocumentType.EXPENSE_REPORT: [
            "expense report", "reimbursement", "expenses",
            "mileage", "per diem", "travel expenses"
        ],
    }
    
    def classify(self, text: str) -> Tuple[DocumentType, float]:
        """Classify document based on text content."""
        text_lower = text.lower()
        scores = {}
        
        for doc_type, patterns in self.PATTERNS.items():
            score = 0
            matches = 0
            for pattern in patterns:
                if pattern in text_lower:
                    matches += 1
                    score += 1
            
            if matches > 0:
                scores[doc_type] = score / len(patterns)
        
        if not scores:
            return DocumentType.UNKNOWN, 0.0
        
        best_type = max(scores.keys(), key=lambda k: scores[k])
        confidence = min(scores[best_type] * 2, 1.0)  # Scale up, cap at 1.0
        
        return best_type, confidence


class InvoiceExtractor:
    """Extract structured data from invoices."""
    
    async def extract(self, text: str, ocr_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Extract invoice fields."""
        extraction_service = ExtractionService()
        result = await extraction_service.extract_invoice_data(text)
        return result.fields


class ReceiptExtractor:
    """Extract structured data from receipts."""
    
    async def extract(self, text: str, ocr_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Extract receipt fields."""
        extraction_service = ExtractionService()
        result = await extraction_service.extract_receipt_data(text)
        return result.fields


class BankStatementExtractor:
    """Extract structured data from bank statements."""
    
    async def extract(self, text: str, ocr_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Extract bank statement data."""
        extraction_service = ExtractionService()
        result = await extraction_service.extract_bank_statement_data(text)
        return result.fields


class ContractExtractor:
    """Extract structured data from contracts."""
    
    async def extract(self, text: str, ocr_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Extract contract information."""
        import re
        
        fields = {}
        
        # Extract parties
        party_patterns = [
            r'between\s+([A-Z][^,\n]+)',
            r'(?:party|parties)[:\s]+([A-Z][^,\n]+)',
        ]
        parties = []
        for pattern in party_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            parties.extend(matches)
        if parties:
            fields["parties"] = list(set(parties))[:5]
        
        # Extract dates
        date_pattern = r'(?:effective|dated?|as of)\s*[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
        dates = re.findall(date_pattern, text, re.IGNORECASE)
        if dates:
            fields["effective_date"] = dates[0]
        
        # Extract term length
        term_patterns = [
            r'term[:\s]+(\d+)\s*(year|month|day)',
            r'for\s+a\s+period\s+of\s+(\d+)\s*(year|month|day)',
        ]
        for pattern in term_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                fields["term_length"] = f"{match.group(1)} {match.group(2)}s"
                break
        
        return fields


class UniversalDocumentProcessor:
    """
    Process any business document with automatic classification.
    
    Workflow:
    1. Fetch/receive document
    2. Classify document type
    3. Perform OCR if needed
    4. Route to specialized extractor
    5. Validate extraction
    6. Generate embeddings (optional)
    7. Store results
    """
    
    def __init__(self):
        self.classifier = DocumentClassifier()
        self.ocr_service = OCRService()
        self.extractors = {
            DocumentType.INVOICE: InvoiceExtractor(),
            DocumentType.RECEIPT: ReceiptExtractor(),
            DocumentType.BANK_STATEMENT: BankStatementExtractor(),
            DocumentType.CONTRACT: ContractExtractor(),
        }
        self.logger = logger.bind(service="document_processor")
    
    async def process(
        self,
        source: str,
        source_type: str = "path",  # "path", "bytes", "url"
        file_data: Optional[bytes] = None,
        file_type: Optional[str] = None,
        document_id: Optional[str] = None,
    ) -> ProcessingResult:
        """
        Process a document from various sources.
        
        Args:
            source: File path, URL, or identifier
            source_type: Type of source
            file_data: Raw file bytes if source_type is "bytes"
            file_type: File extension (pdf, png, jpg)
            document_id: Optional pre-assigned document ID
            
        Returns:
            ProcessingResult with extracted data
        """
        start_time = datetime.utcnow()
        doc_id = document_id or str(uuid.uuid4())
        
        self.logger.info(
            "processing_started",
            document_id=doc_id,
            source_type=source_type
        )
        
        try:
            # Step 1: Get raw text via OCR
            ocr_result = await self._perform_ocr(source, source_type, file_data, file_type)
            
            if not ocr_result.text:
                return ProcessingResult(
                    document_id=doc_id,
                    document_type=DocumentType.UNKNOWN,
                    confidence=0,
                    extracted_data={},
                    status=ProcessingStatus.FAILED,
                    review_reasons=["Failed to extract text from document"],
                )
            
            # Step 2: Classify document
            doc_type, type_confidence = self.classifier.classify(ocr_result.text)
            
            self.logger.info(
                "document_classified",
                document_id=doc_id,
                type=doc_type.value,
                confidence=type_confidence
            )
            
            # Step 3: Extract structured data
            extracted_data = await self._extract_data(
                doc_type, ocr_result.text, ocr_result.to_dict()
            )
            
            # Step 4: Validate extraction
            validation = self._validate_extraction(doc_type, extracted_data)
            
            # Step 5: Determine status
            combined_confidence = (type_confidence + ocr_result.confidence + validation["confidence"]) / 3
            review_reasons = validation.get("issues", [])
            
            if type_confidence < 0.5:
                review_reasons.append("Low document type confidence")
            if ocr_result.confidence < 0.7:
                review_reasons.append("Low OCR confidence")
            
            status = (
                ProcessingStatus.COMPLETED
                if combined_confidence >= 0.85 and not review_reasons
                else ProcessingStatus.NEEDS_REVIEW
            )
            
            # Calculate processing time
            duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            result = ProcessingResult(
                document_id=doc_id,
                document_type=doc_type,
                confidence=combined_confidence,
                extracted_data=extracted_data,
                raw_text=ocr_result.text,
                page_count=len(ocr_result.pages) if ocr_result.pages else 1,
                status=status,
                review_reasons=review_reasons,
                processing_time_ms=duration_ms,
            )
            
            self.logger.info(
                "processing_completed",
                document_id=doc_id,
                status=status.value,
                confidence=combined_confidence,
                duration_ms=duration_ms
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                "processing_failed",
                document_id=doc_id,
                error=str(e)
            )
            
            return ProcessingResult(
                document_id=doc_id,
                document_type=DocumentType.UNKNOWN,
                confidence=0,
                extracted_data={},
                status=ProcessingStatus.FAILED,
                review_reasons=[f"Processing error: {str(e)}"],
            )
    
    async def process_batch(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[ProcessingResult]:
        """
        Process multiple documents.
        
        Args:
            documents: List of dicts with 'source', 'source_type', etc.
            
        Returns:
            List of ProcessingResult
        """
        results = []
        for doc in documents:
            result = await self.process(**doc)
            results.append(result)
        return results
    
    async def _perform_ocr(
        self,
        source: str,
        source_type: str,
        file_data: Optional[bytes],
        file_type: Optional[str]
    ) -> OCRResult:
        """Perform OCR on the document."""
        if source_type == "path":
            return await self.ocr_service.extract_text(source)
        elif source_type == "bytes" and file_data:
            return await self.ocr_service.extract_text_from_bytes(
                file_data, file_type or "pdf"
            )
        elif source_type == "url":
            # Download first
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(source) as response:
                    if response.status == 200:
                        data = await response.read()
                        # Guess file type from URL or content-type
                        content_type = response.headers.get("Content-Type", "")
                        if "pdf" in content_type:
                            ft = "pdf"
                        elif "png" in content_type:
                            ft = "png"
                        elif "jpeg" in content_type or "jpg" in content_type:
                            ft = "jpg"
                        else:
                            ft = Path(source).suffix.lstrip(".") or "pdf"
                        return await self.ocr_service.extract_text_from_bytes(data, ft)
            
            return OCRResult(text="", confidence=0, pages=[])
        else:
            return OCRResult(text="", confidence=0, pages=[])
    
    async def _extract_data(
        self,
        doc_type: DocumentType,
        text: str,
        ocr_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract structured data using appropriate extractor."""
        extractor = self.extractors.get(doc_type)
        
        if extractor:
            return await extractor.extract(text, ocr_data)
        
        # Generic extraction for unknown types
        from app.services.ocr import ocr_service
        return ocr_service.extract_structured_data(text)
    
    def _validate_extraction(
        self,
        doc_type: DocumentType,
        extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate extracted data quality."""
        issues = []
        confidence = 1.0
        
        # Check for required fields based on document type
        required_fields = {
            DocumentType.INVOICE: ["invoice_number", "total_amount", "vendor_name"],
            DocumentType.RECEIPT: ["merchant_name", "total_amount"],
            DocumentType.BANK_STATEMENT: ["account_number", "transactions"],
            DocumentType.CONTRACT: ["parties"],
        }
        
        required = required_fields.get(doc_type, [])
        missing = [f for f in required if not extracted_data.get(f)]
        
        if missing:
            issues.append(f"Missing required fields: {', '.join(missing)}")
            confidence -= len(missing) * 0.15
        
        # Check data quality
        if doc_type in [DocumentType.INVOICE, DocumentType.RECEIPT]:
            total = extracted_data.get("total_amount")
            if total is not None and (total <= 0 or total > 1000000):
                issues.append(f"Unusual total amount: {total}")
                confidence -= 0.2
        
        return {
            "confidence": max(0, confidence),
            "issues": issues,
            "valid": len(issues) == 0
        }


# Global processor instance
document_processor = UniversalDocumentProcessor()


# Convenience functions
async def process_document(
    source: str,
    source_type: str = "path",
    **kwargs
) -> ProcessingResult:
    """Process a single document."""
    return await document_processor.process(source, source_type, **kwargs)


async def classify_document(text: str) -> Tuple[DocumentType, float]:
    """Classify document type from text."""
    classifier = DocumentClassifier()
    return classifier.classify(text)
