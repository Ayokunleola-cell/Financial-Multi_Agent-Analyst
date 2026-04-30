"""
Bank Reconciliation Agent
Automated bank statement reconciliation
Stage 2: Essential Agents
"""
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from decimal import Decimal
import uuid
import structlog

from app.agents.base import BaseAgent, AgentCapability, AgentStatus
from app.agents.state import AgentState
from app.agents.registry import register_agent
from app.services.ocr import OCRService
from app.services.extraction import ExtractionService
from app.core.config import settings

logger = structlog.get_logger()


@register_agent
class BankReconciliationAgent(BaseAgent):
    """
    Bank reconciliation agent for matching bank transactions to accounting records.
    
    Capabilities:
    - Import bank statements (PDF, CSV, OFX)
    - Match transactions to GL entries
    - Identify discrepancies
    - Auto-clear matching transactions
    - Generate reconciliation reports
    """
    
    def __init__(self, **kwargs):
        super().__init__(
            name="BankReconciliationAgent",
            capabilities=[
                AgentCapability.DATA_EXTRACTION,
                AgentCapability.FINANCIAL_ANALYSIS,
                AgentCapability.DECISION_MAKING
            ],
            **kwargs
        )
        self.ocr_service = OCRService()
        self.extraction_service = ExtractionService()
        self.version = "2.0.0"
        
        # Matching tolerance for amounts
        self.amount_tolerance = 0.01
        self.date_tolerance_days = 3
    
    async def execute(self, state: AgentState) -> AgentState:
        """
        Execute bank reconciliation workflow.
        
        Expected input_data:
        - bank_statement_path or bank_statement_data: Bank statement source
        - account_id: Bank account ID to reconcile
        - period_start: Start of reconciliation period
        - period_end: End of reconciliation period
        """
        self.logger.info("starting_bank_reconciliation", execution_id=state.get("execution_id"))
        
        input_data = state.get("input_data", {})
        organization_id = state.get("organization_id")
        
        # Step 1: Extract bank statement data
        state["current_step"] = "extract_statement"
        bank_transactions = await self._extract_bank_data(input_data)
        
        if not bank_transactions:
            state["error"] = "Failed to extract bank statement data"
            state["status"] = AgentStatus.FAILED.value
            return state
        
        state["intermediate_results"]["bank_transactions"] = {
            "count": len(bank_transactions),
            "total_debits": sum(t["amount"] for t in bank_transactions if t["type"] == "debit"),
            "total_credits": sum(t["amount"] for t in bank_transactions if t["type"] == "credit")
        }
        state["steps_completed"].append("extract_statement")
        
        # Step 2: Get book transactions from GL
        state["current_step"] = "get_book_transactions"
        book_transactions = await self._get_book_transactions(
            input_data.get("account_id"),
            input_data.get("period_start"),
            input_data.get("period_end"),
            organization_id
        )
        
        state["intermediate_results"]["book_transactions"] = {
            "count": len(book_transactions)
        }
        state["steps_completed"].append("get_book_transactions")
        
        # Step 3: Match transactions
        state["current_step"] = "match_transactions"
        match_result = await self._match_transactions(bank_transactions, book_transactions)
        
        state["intermediate_results"]["matching"] = {
            "matched": len(match_result["matched"]),
            "unmatched_bank": len(match_result["unmatched_bank"]),
            "unmatched_book": len(match_result["unmatched_book"]),
            "match_rate": match_result["match_rate"]
        }
        state["steps_completed"].append("match_transactions")
        
        # Step 4: Identify discrepancies
        state["current_step"] = "identify_discrepancies"
        discrepancies = await self._identify_discrepancies(match_result, bank_transactions, book_transactions)
        
        state["intermediate_results"]["discrepancies"] = discrepancies
        state["steps_completed"].append("identify_discrepancies")
        
        # Step 5: Auto-clear matching transactions
        state["current_step"] = "auto_clear"
        cleared = await self._auto_clear_matches(match_result["matched"])
        
        state["intermediate_results"]["cleared"] = cleared
        state["steps_completed"].append("auto_clear")
        
        # Step 6: Generate reconciliation report
        state["current_step"] = "generate_report"
        report = await self._generate_reconciliation_report(
            bank_transactions,
            book_transactions,
            match_result,
            discrepancies,
            input_data
        )
        
        state["steps_completed"].append("generate_report")
        
        # Build output
        state["output_data"] = {
            "reconciliation_id": str(uuid.uuid4()),
            "account_id": input_data.get("account_id"),
            "period": {
                "start": input_data.get("period_start"),
                "end": input_data.get("period_end")
            },
            "bank_ending_balance": report["bank_ending_balance"],
            "book_ending_balance": report["book_ending_balance"],
            "adjusted_book_balance": report["adjusted_book_balance"],
            "difference": report["difference"],
            "is_reconciled": report["is_reconciled"],
            "statistics": {
                "bank_transactions": len(bank_transactions),
                "book_transactions": len(book_transactions),
                "matched": len(match_result["matched"]),
                "match_rate": f"{match_result['match_rate']:.1%}"
            },
            "unmatched_items": {
                "bank": match_result["unmatched_bank"],
                "book": match_result["unmatched_book"]
            },
            "adjustments": report["adjustments"],
            "requires_review": not report["is_reconciled"]
        }
        
        state["status"] = AgentStatus.COMPLETED.value
        
        self.logger.info(
            "bank_reconciliation_completed",
            execution_id=state.get("execution_id"),
            is_reconciled=report["is_reconciled"],
            difference=report["difference"]
        )
        
        return state
    
    async def _extract_bank_data(self, input_data: Dict[str, Any]) -> List[Dict]:
        """Extract transactions from bank statement."""
        
        # If data provided directly (e.g., from API import)
        if input_data.get("bank_statement_data"):
            return input_data["bank_statement_data"]
        
        # If PDF/document provided
        statement_path = input_data.get("bank_statement_path")
        if statement_path:
            ocr_result = await self.ocr_service.extract_text(statement_path)
            extraction_result = await self.extraction_service.extract_bank_statement_data(ocr_result.text)
            return extraction_result.fields.get("transactions", [])
        
        # Simulated bank transactions for demo
        return [
            {"date": "2024-01-15", "description": "Wire Transfer - Acme Corp", "amount": 5000.00, "type": "credit", "reference": "WT001"},
            {"date": "2024-01-16", "description": "Check #1234", "amount": 1500.00, "type": "debit", "reference": "1234"},
            {"date": "2024-01-17", "description": "ACH Payment - Vendor Inc", "amount": 2500.00, "type": "debit", "reference": "ACH002"},
            {"date": "2024-01-18", "description": "Deposit", "amount": 10000.00, "type": "credit", "reference": "DEP001"},
            {"date": "2024-01-19", "description": "Bank Fee", "amount": 25.00, "type": "debit", "reference": "FEE"},
        ]
    
    async def _get_book_transactions(
        self,
        account_id: Optional[str],
        period_start: Optional[str],
        period_end: Optional[str],
        organization_id: Optional[int]
    ) -> List[Dict]:
        """Get transactions from general ledger."""
        # In production, would query GL database
        # Simulated book transactions
        return [
            {"date": "2024-01-15", "description": "Invoice Payment - Acme Corp", "amount": 5000.00, "type": "credit", "gl_entry_id": "GL001"},
            {"date": "2024-01-16", "description": "Check #1234 - Office Supplies", "amount": 1500.00, "type": "debit", "gl_entry_id": "GL002"},
            {"date": "2024-01-17", "description": "Vendor Payment - Vendor Inc", "amount": 2500.00, "type": "debit", "gl_entry_id": "GL003"},
            {"date": "2024-01-18", "description": "Customer Deposit", "amount": 10000.00, "type": "credit", "gl_entry_id": "GL004"},
            # Note: Bank fee not in books yet - unmatched item
        ]
    
    async def _match_transactions(
        self,
        bank_transactions: List[Dict],
        book_transactions: List[Dict]
    ) -> Dict[str, Any]:
        """Match bank transactions to book transactions."""
        matched = []
        unmatched_bank = []
        unmatched_book = list(book_transactions)
        
        for bank_txn in bank_transactions:
            match_found = False
            
            for book_txn in unmatched_book:
                # Check if transactions match
                if self._transactions_match(bank_txn, book_txn):
                    matched.append({
                        "bank": bank_txn,
                        "book": book_txn,
                        "match_type": "exact" if bank_txn["amount"] == book_txn["amount"] else "fuzzy"
                    })
                    unmatched_book.remove(book_txn)
                    match_found = True
                    break
            
            if not match_found:
                unmatched_bank.append(bank_txn)
        
        total_transactions = len(bank_transactions) + len(book_transactions)
        match_rate = (len(matched) * 2) / total_transactions if total_transactions > 0 else 0
        
        return {
            "matched": matched,
            "unmatched_bank": unmatched_bank,
            "unmatched_book": unmatched_book,
            "match_rate": match_rate
        }
    
    def _transactions_match(self, bank_txn: Dict, book_txn: Dict) -> bool:
        """Check if two transactions match."""
        # Check amount (with tolerance)
        amount_diff = abs(float(bank_txn["amount"]) - float(book_txn["amount"]))
        if amount_diff > self.amount_tolerance:
            return False
        
        # Check type
        if bank_txn["type"] != book_txn["type"]:
            return False
        
        # Check date (with tolerance)
        bank_date = datetime.fromisoformat(bank_txn["date"])
        book_date = datetime.fromisoformat(book_txn["date"])
        date_diff = abs((bank_date - book_date).days)
        if date_diff > self.date_tolerance_days:
            return False
        
        return True
    
    async def _identify_discrepancies(
        self,
        match_result: Dict,
        bank_transactions: List[Dict],
        book_transactions: List[Dict]
    ) -> Dict[str, Any]:
        """Identify and categorize discrepancies."""
        discrepancies = []
        
        # Bank items not in books (potential missing GL entries)
        for txn in match_result["unmatched_bank"]:
            discrepancies.append({
                "type": "bank_only",
                "description": f"Bank transaction not in books: {txn['description']}",
                "amount": txn["amount"],
                "date": txn["date"],
                "suggested_action": "Create GL entry" if txn["type"] == "debit" else "Record receipt"
            })
        
        # Book items not in bank (outstanding items)
        for txn in match_result["unmatched_book"]:
            discrepancies.append({
                "type": "book_only",
                "description": f"Book entry not in bank: {txn['description']}",
                "amount": txn["amount"],
                "date": txn["date"],
                "suggested_action": "Outstanding check" if txn["type"] == "debit" else "Deposit in transit"
            })
        
        # Categorize
        return {
            "total": len(discrepancies),
            "by_type": {
                "bank_only": len([d for d in discrepancies if d["type"] == "bank_only"]),
                "book_only": len([d for d in discrepancies if d["type"] == "book_only"])
            },
            "items": discrepancies
        }
    
    async def _auto_clear_matches(self, matched: List[Dict]) -> Dict[str, Any]:
        """Auto-clear matched transactions."""
        cleared_count = 0
        
        for match in matched:
            if match["match_type"] == "exact":
                # In production, would mark GL entry as cleared
                cleared_count += 1
        
        return {
            "cleared_count": cleared_count,
            "cleared_amount": sum(m["bank"]["amount"] for m in matched if m["match_type"] == "exact")
        }
    
    async def _generate_reconciliation_report(
        self,
        bank_transactions: List[Dict],
        book_transactions: List[Dict],
        match_result: Dict,
        discrepancies: Dict,
        input_data: Dict
    ) -> Dict[str, Any]:
        """Generate reconciliation report."""
        
        # Calculate balances
        bank_ending_balance = input_data.get("bank_ending_balance", 50000.00)
        book_ending_balance = input_data.get("book_ending_balance", 49975.00)
        
        # Adjustments
        adjustments = []
        
        # Outstanding checks (book debits not in bank)
        outstanding_checks = sum(
            t["amount"] for t in match_result["unmatched_book"] 
            if t["type"] == "debit"
        )
        if outstanding_checks:
            adjustments.append({
                "type": "outstanding_checks",
                "description": "Less: Outstanding checks",
                "amount": -outstanding_checks
            })
        
        # Deposits in transit (book credits not in bank)
        deposits_in_transit = sum(
            t["amount"] for t in match_result["unmatched_book"] 
            if t["type"] == "credit"
        )
        if deposits_in_transit:
            adjustments.append({
                "type": "deposits_in_transit",
                "description": "Add: Deposits in transit",
                "amount": deposits_in_transit
            })
        
        # Bank fees not recorded
        unrecorded_fees = sum(
            t["amount"] for t in match_result["unmatched_bank"]
            if "fee" in t["description"].lower()
        )
        if unrecorded_fees:
            adjustments.append({
                "type": "unrecorded_fees",
                "description": "Less: Unrecorded bank fees",
                "amount": -unrecorded_fees
            })
        
        # Calculate adjusted book balance
        adjustment_total = sum(a["amount"] for a in adjustments)
        adjusted_book_balance = book_ending_balance + adjustment_total
        
        difference = round(bank_ending_balance - adjusted_book_balance, 2)
        
        return {
            "bank_ending_balance": bank_ending_balance,
            "book_ending_balance": book_ending_balance,
            "adjustments": adjustments,
            "adjustment_total": adjustment_total,
            "adjusted_book_balance": adjusted_book_balance,
            "difference": difference,
            "is_reconciled": abs(difference) < 0.01
        }
