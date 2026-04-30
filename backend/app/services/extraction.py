"""
Extraction Service - LLM-powered data extraction from documents
Stage 2: Essential Agents
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from decimal import Decimal
import json
import re
import structlog

from app.core.config import settings

logger = structlog.get_logger()


class ExtractionResult:
    """Result from data extraction."""
    
    def __init__(
        self,
        fields: Dict[str, Any],
        confidence: float,
        needs_review: bool = False,
        review_reasons: List[str] = None
    ):
        self.fields = fields
        self.confidence = confidence
        self.needs_review = needs_review
        self.review_reasons = review_reasons or []
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "fields": self.fields,
            "confidence": self.confidence,
            "needs_review": self.needs_review,
            "review_reasons": self.review_reasons
        }


class ExtractionService:
    """
    LLM-powered extraction service for structured data from documents.
    Supports invoices, receipts, contracts, and other business documents.
    """
    
    def __init__(self):
        self.logger = logger.bind(service="extraction")
    
    async def extract_invoice_data(self, text: str) -> ExtractionResult:
        """
        Extract structured data from invoice text.
        
        Returns:
            ExtractionResult with invoice fields
        """
        self.logger.info("extracting_invoice_data")
        
        prompt = f"""Extract the following fields from this invoice text. 
Return a JSON object with these exact keys:

Required fields:
- invoice_number: The invoice number/ID
- invoice_date: Date in YYYY-MM-DD format
- due_date: Due date in YYYY-MM-DD format (if present)
- vendor_name: Name of the vendor/supplier
- vendor_address: Full vendor address (if present)
- vendor_tax_id: Vendor's tax ID/EIN (if present)
- customer_name: Name of the customer/buyer (if present)
- customer_address: Customer address (if present)
- subtotal: Subtotal amount before tax (numeric)
- tax_amount: Tax amount (numeric, 0 if not present)
- total_amount: Total amount due (numeric)
- currency: Currency code (e.g., USD, EUR)
- line_items: Array of objects with: description, quantity, unit_price, amount
- payment_terms: Payment terms (e.g., Net 30)
- po_number: Purchase order number (if referenced)

If a field is not found, use null.
For amounts, use numbers without currency symbols.
For dates, convert to YYYY-MM-DD format.

Invoice text:
{text}

Return ONLY valid JSON, no explanation:"""

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.openai_api_key)
            
            response = client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": "You are a precise data extraction assistant. Extract only what is explicitly present in the document."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Clean JSON if wrapped in markdown
            if result_text.startswith("```"):
                result_text = re.sub(r'^```json?\n?', '', result_text)
                result_text = re.sub(r'\n?```$', '', result_text)
            
            fields = json.loads(result_text)
            
            # Validate and calculate confidence
            confidence, needs_review, review_reasons = self._validate_invoice_fields(fields)
            
            return ExtractionResult(
                fields=fields,
                confidence=confidence,
                needs_review=needs_review,
                review_reasons=review_reasons
            )
            
        except json.JSONDecodeError as e:
            self.logger.error("json_parse_error", error=str(e))
            return ExtractionResult(
                fields={},
                confidence=0,
                needs_review=True,
                review_reasons=["Failed to parse extraction result"]
            )
        except Exception as e:
            self.logger.error("extraction_error", error=str(e))
            # Return fallback/demo data instead of crashing
            self.logger.warning("using_fallback_extraction", reason=str(e))
            fallback_fields = self._extract_with_regex(text)
            return ExtractionResult(
                fields=fallback_fields,
                confidence=0.3,
                needs_review=True,
                review_reasons=[f"LLM extraction failed: {str(e)[:100]}", "Using regex fallback extraction"]
            )
    
    async def extract_receipt_data(self, text: str) -> ExtractionResult:
        """Extract structured data from receipt text."""
        self.logger.info("extracting_receipt_data")
        
        prompt = f"""Extract the following fields from this receipt text.
Return a JSON object with these exact keys:

- merchant_name: Name of the store/merchant
- merchant_address: Address (if present)
- transaction_date: Date in YYYY-MM-DD format
- transaction_time: Time in HH:MM format (if present)
- items: Array of objects with: description, quantity, unit_price, amount
- subtotal: Subtotal before tax (numeric)
- tax_amount: Tax amount (numeric)
- tip_amount: Tip/gratuity amount (numeric, 0 if none)
- total_amount: Total amount (numeric)
- payment_method: Payment method used (cash, credit, etc.)
- card_last_four: Last 4 digits of card (if present)
- category: Expense category (meals, travel, supplies, etc.)

Receipt text:
{text}

Return ONLY valid JSON:"""

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.openai_api_key)
            
            response = client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": "You are a precise receipt data extraction assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            if result_text.startswith("```"):
                result_text = re.sub(r'^```json?\n?', '', result_text)
                result_text = re.sub(r'\n?```$', '', result_text)
            
            fields = json.loads(result_text)
            
            confidence, needs_review, review_reasons = self._validate_receipt_fields(fields)
            
            return ExtractionResult(
                fields=fields,
                confidence=confidence,
                needs_review=needs_review,
                review_reasons=review_reasons
            )
            
        except Exception as e:
            self.logger.error("receipt_extraction_error", error=str(e))
            return ExtractionResult(
                fields={},
                confidence=0,
                needs_review=True,
                review_reasons=[str(e)]
            )
    
    async def extract_bank_statement_data(self, text: str) -> ExtractionResult:
        """Extract transactions from bank statement text."""
        self.logger.info("extracting_bank_statement_data")
        
        prompt = f"""Extract bank statement information from this text.
Return a JSON object with:

- bank_name: Name of the bank
- account_number: Account number (masked if shown that way)
- statement_period_start: Start date (YYYY-MM-DD)
- statement_period_end: End date (YYYY-MM-DD)
- beginning_balance: Opening balance (numeric)
- ending_balance: Closing balance (numeric)
- transactions: Array of objects with:
  - date: Transaction date (YYYY-MM-DD)
  - description: Transaction description
  - amount: Amount (positive for credits, negative for debits)
  - type: "credit" or "debit"
  - running_balance: Balance after transaction (if shown)

Bank statement text:
{text}

Return ONLY valid JSON:"""

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.openai_api_key)
            
            response = client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": "You are a precise bank statement extraction assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=4000
            )
            
            result_text = response.choices[0].message.content.strip()
            
            if result_text.startswith("```"):
                result_text = re.sub(r'^```json?\n?', '', result_text)
                result_text = re.sub(r'\n?```$', '', result_text)
            
            fields = json.loads(result_text)
            
            return ExtractionResult(
                fields=fields,
                confidence=0.85,
                needs_review=False,
                review_reasons=[]
            )
            
        except Exception as e:
            self.logger.error("bank_statement_extraction_error", error=str(e))
            return ExtractionResult(
                fields={},
                confidence=0,
                needs_review=True,
                review_reasons=[str(e)]
            )
    
    def _validate_invoice_fields(self, fields: Dict) -> tuple:
        """Validate extracted invoice fields and determine confidence."""
        required_fields = ["invoice_number", "vendor_name", "total_amount", "invoice_date"]
        review_reasons = []
        
        # Check required fields
        missing_required = [f for f in required_fields if not fields.get(f)]
        if missing_required:
            review_reasons.append(f"Missing required fields: {', '.join(missing_required)}")
        
        # Validate amounts
        total = fields.get("total_amount")
        subtotal = fields.get("subtotal")
        tax = fields.get("tax_amount", 0)
        
        if total and subtotal and tax is not None:
            try:
                calculated_total = float(subtotal) + float(tax)
                if abs(float(total) - calculated_total) > 0.01:
                    review_reasons.append(f"Amount mismatch: subtotal ({subtotal}) + tax ({tax}) ≠ total ({total})")
            except (ValueError, TypeError):
                pass
        
        # Validate line items total
        line_items = fields.get("line_items", [])
        if line_items and subtotal:
            try:
                items_total = sum(float(item.get("amount", 0)) for item in line_items)
                if abs(items_total - float(subtotal)) > 0.01:
                    review_reasons.append(f"Line items total ({items_total}) doesn't match subtotal ({subtotal})")
            except (ValueError, TypeError):
                pass
        
        # Calculate confidence
        confidence = 1.0
        confidence -= len(missing_required) * 0.15
        confidence -= len(review_reasons) * 0.1
        confidence = max(0, min(1, confidence))
        
        needs_review = confidence < settings.auto_approve_threshold or len(review_reasons) > 0
        
        return confidence, needs_review, review_reasons
    
    def _extract_with_regex(self, text: str) -> Dict[str, Any]:
        """Fallback regex-based extraction when LLM is unavailable."""
        import re
        from datetime import datetime
        
        fields: Dict[str, Any] = {
            "invoice_number": None,
            "invoice_date": None,
            "due_date": None,
            "vendor_name": None,
            "vendor_address": None,
            "vendor_tax_id": None,
            "customer_name": None,
            "customer_address": None,
            "subtotal": None,
            "tax_amount": 0,
            "total_amount": None,
            "currency": "USD",
            "line_items": [],
            "payment_terms": None,
            "po_number": None,
        }
        
        # Try to extract invoice number
        inv_match = re.search(r'(?:invoice|inv)[\s#:.-]*(\w[\w-]{2,20})', text, re.IGNORECASE)
        if inv_match:
            fields["invoice_number"] = inv_match.group(1)
        
        # Try to extract dates (MM/DD/YYYY or YYYY-MM-DD)
        date_matches = re.findall(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b', text)
        if date_matches:
            fields["invoice_date"] = date_matches[0]
            if len(date_matches) > 1:
                fields["due_date"] = date_matches[1]
        
        # Try to extract amounts (dollar amounts)
        amount_matches = re.findall(r'\$\s?([\d,]+\.?\d*)', text)
        if amount_matches:
            amounts = [float(a.replace(',', '')) for a in amount_matches]
            amounts.sort()
            fields["total_amount"] = amounts[-1] if amounts else 0
            if len(amounts) > 1:
                fields["subtotal"] = amounts[-2]
        
        # Try to extract vendor name (first line or after "From:")
        from_match = re.search(r'(?:from|vendor|supplier|bill from)[\s:]+([^\n]+)', text, re.IGNORECASE)
        if from_match:
            fields["vendor_name"] = from_match.group(1).strip()[:100]
        elif text.strip():
            # Use first non-empty line as vendor name
            first_line = text.strip().split('\n')[0].strip()
            if first_line and len(first_line) < 100:
                fields["vendor_name"] = first_line
        
        if not fields["vendor_name"]:
            fields["vendor_name"] = "Unknown Vendor"
        
        if not fields["total_amount"]:
            fields["total_amount"] = 0
            
        if not fields["invoice_number"]:
            fields["invoice_number"] = f"INV-FALLBACK-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        return fields

    def _validate_receipt_fields(self, fields: Dict) -> tuple:
        """Validate extracted receipt fields."""
        required_fields = ["merchant_name", "total_amount", "transaction_date"]
        review_reasons = []
        
        missing_required = [f for f in required_fields if not fields.get(f)]
        if missing_required:
            review_reasons.append(f"Missing required fields: {', '.join(missing_required)}")
        
        confidence = 1.0 - (len(missing_required) * 0.2)
        confidence = max(0, min(1, confidence))
        
        needs_review = confidence < settings.auto_approve_threshold
        
        return confidence, needs_review, review_reasons
