
import os
from typing import Dict, Any, List
import anthropic
from datetime import datetime

class AnalysisAgent:
    """
    Agent responsible for aggregating data and generating deep insights using Claude.
    """
    def __init__(self, api_key: str = None):
        import os
        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if key:
            self.client = anthropic.Anthropic(api_key=key)
        else:
            self.client = None
            print("WARNING: ANTHROPIC_API_KEY not found. AnalysisAgent running in MOCK mode.")
            
        self.model = "claude-3-opus-20240229"

    async def gather_data(self) -> Dict[str, Any]:
        """
        Simulate gathering data from various sources (Database, APIs).
        In a real scenario, this would query your DB or external APIs.
        """
        # Mock Data for now
        return {
            "period": "Q3 2024",
            "financials": {
                "total_revenue": 1500000,
                "total_expenses": 980000,
                "net_profit": 520000,
                "cash_on_hand": 300000,
                "burn_rate": 85000
            },
            "sales_pipeline": {
                "open_deals": 45,
                "potential_value": 3500000,
                "win_rate": 0.32
            },
            "market_trends": [
                "competitor_X_launched_AI_feature",
                "interest_rates_rising",
                "tech_sector_slowing_down"
            ],
            "operational_metrics": {
                "customer_churn": 0.045,
                "nps_score": 62,
                "avg_ticket_response_time": "4.5h"
            }
        }

    async def generate_deep_report(self, focus_area: str = "general") -> str:
        """
        Generate a comprehensive analysis report using Claude.
        """
        data = await self.gather_data()
        
        if not self.client:
            return self._generate_mock_report(data, focus_area)

        prompt = f"""
        You are an expert Financial Analyst and Strategic Advisor.
        Analyze the following business data for the period {data['period']} and provide a "Deep Analysis Report".
        
        Data Sources:
        - Financials: {data['financials']}
        - Sales Pipeline: {data['sales_pipeline']}
        - Market Context: {data['market_trends']}
        - Operations: {data['operational_metrics']}
        
        Focus Area: {focus_area}
        
        Structure your report in Markdown:
        1. **Executive Summary**: High-level verdict (Bullish/Bearish/Neutral).
        2. **Financial Health**: Analysis of margins, burn rate, and cash runway.
        3. **Strategic Risks**: Identify red flags (e.g., churn vs growth).
        4. **Opportunity Analysis**: Where should we invest based on pipeline & market?
        5. **CEO Action Plan**: 3-5 concrete, prioritized steps for next week.
        
        Tone: Professional, incisive, no-fluff. Use bullet points and bold text for emphasis.
        """

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                temperature=0.7,
                system="You are a senior business intelligence analyst.",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return message.content[0].text
        except Exception as e:
            return f"Error creating analysis: {str(e)}"

    def _generate_mock_report(self, data: Dict[str, Any], focus_area: str) -> str:
        """Fallback mock report when API is unavailable."""
        return f"""
# Deep Analysis Report (MOCK MODE)
**Period:** {data['period']} | **Focus:** {focus_area.title()}

> **Note:** This is a simulated report because `ANTHROPIC_API_KEY` was not found.

## 1. Executive Summary
**Verdict: Bullish with Caution**
The company shows strong profitability with a **34.6% Net Profit Margin** ({data['financials']['net_profit']}/{data['financials']['total_revenue']}). However, market headwinds ("tech_sector_slowing_down") require defensive positioning.

## 2. Financial Health
*   **Revenue:** Reduced growth velocity but stable base.
*   **Cash Runway:** With $300k on hand and $85k burn, runway is **~3.5 months**. *Critical Action Required: Raise capital or accelerate collections.*
*   **Margins:** Healthy, allowing for reinvestment in R&D.

## 3. Strategic Risks
*   **Market:** Competitor X's AI feature poses a direct threat to our core value prop.
*   **Churn:** Customer churn at {data['operational_metrics']['customer_churn']*100}% is acceptable but trending up.

## 4. Opportunity Analysis
*   **Sales:** Pipeline of $3.5M with 32% win rate implies **$1.1M projected revenue**. Close these deals to extend runway.
*   **Product:** Counter Competitor X by leveraging our proprietary data MOAT.

## 5. CEO Action Plan
1.  **Extend Runway:** Immediate focus on closing top 3 pipeline deals to boost cash.
2.  **Product Defense:** Launch "AI Shield" feature branding to counter competitor noise.
3.  **Customer Success:** dedicate resources to reduce churn below 4% next quarter.
"""

# Singleton (factory) if needed, or instantiate per request
analysis_agent = AnalysisAgent()
