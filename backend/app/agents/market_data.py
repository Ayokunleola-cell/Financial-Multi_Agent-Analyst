"""
Market Data Agent
Responsible for fetching real-time and historical market data.
"""
from typing import Any, Dict, Optional
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from app.agents.base import BaseAgent


class MarketDataAgent(BaseAgent):
    """Agent for retrieving market data from various sources."""
    
    def __init__(self):
        super().__init__("MarketDataAgent")
        self.cache = {}
        self.cache_ttl = 60  # seconds
        
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch market data based on the query."""
        try:
            ticker = state.get("ticker")
            if not ticker:
                # Try to extract ticker from query
                ticker = self._extract_ticker(state.get("query", ""))
                
            if not ticker:
                state["market_data"] = {"error": "No ticker symbol provided"}
                return state
            
            await self.log_action("fetch_market_data", {"ticker": ticker})
            
            # Fetch all relevant data
            quote = await self.get_quote(ticker)
            historical = await self.get_historical(ticker, period="1y")
            fundamentals = await self.get_fundamentals(ticker)
            
            state["market_data"] = {
                "ticker": ticker.upper(),
                "quote": quote,
                "historical": historical,
                "fundamentals": fundamentals,
                "fetched_at": datetime.utcnow().isoformat()
            }
            state["ticker"] = ticker.upper()
            
            return state
            
        except Exception as e:
            return await self.handle_error(e, state)
    
    def _extract_ticker(self, query: str) -> Optional[str]:
        """Extract ticker symbol from natural language query."""
        common_tickers = {
            "apple": "AAPL", "microsoft": "MSFT", "google": "GOOGL",
            "amazon": "AMZN", "meta": "META", "facebook": "META",
            "tesla": "TSLA", "nvidia": "NVDA", "netflix": "NFLX",
            "amd": "AMD", "intel": "INTC", "ibm": "IBM",
            "berkshire": "BRK-B", "jpmorgan": "JPM", "visa": "V",
            "mastercard": "MA", "disney": "DIS", "nike": "NKE",
            "coca-cola": "KO", "pepsi": "PEP", "walmart": "WMT"
        }
        
        query_lower = query.lower()
        for company, ticker in common_tickers.items():
            if company in query_lower:
                return ticker
        
        # Look for ticker-like patterns (all caps, 1-5 letters)
        import re
        patterns = re.findall(r'\b[A-Z]{1,5}\b', query)
        if patterns:
            return patterns[0]
            
        return None
    
    async def get_quote(self, ticker: str) -> Dict[str, Any]:
        """Get real-time stock quote."""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            return {
                "ticker": ticker.upper(),
                "name": info.get("shortName", info.get("longName", ticker)),
                "price": info.get("currentPrice", info.get("regularMarketPrice", 0)),
                "previous_close": info.get("previousClose", 0),
                "open": info.get("open", info.get("regularMarketOpen", 0)),
                "day_high": info.get("dayHigh", info.get("regularMarketDayHigh", 0)),
                "day_low": info.get("dayLow", info.get("regularMarketDayLow", 0)),
                "volume": info.get("volume", info.get("regularMarketVolume", 0)),
                "avg_volume": info.get("averageVolume", 0),
                "market_cap": info.get("marketCap", 0),
                "pe_ratio": info.get("trailingPE", info.get("forwardPE")),
                "eps": info.get("trailingEps"),
                "dividend_yield": info.get("dividendYield"),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
                "beta": info.get("beta"),
                "currency": info.get("currency", "USD"),
                "exchange": info.get("exchange"),
            }
        except Exception as e:
            self.logger.error("quote_fetch_error", ticker=ticker, error=str(e))
            return {"error": str(e)}
    
    async def get_historical(
        self, 
        ticker: str, 
        period: str = "1y",
        interval: str = "1d"
    ) -> Dict[str, Any]:
        """Get historical price data."""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period, interval=interval)
            
            if hist.empty:
                return {"error": "No historical data available"}
            
            # Convert to list of records
            hist = hist.reset_index()
            hist['Date'] = hist['Date'].astype(str)
            
            data = []
            for _, row in hist.iterrows():
                data.append({
                    "date": row['Date'].split()[0] if ' ' in str(row['Date']) else row['Date'],
                    "open": round(row['Open'], 2),
                    "high": round(row['High'], 2),
                    "low": round(row['Low'], 2),
                    "close": round(row['Close'], 2),
                    "volume": int(row['Volume'])
                })
            
            return {
                "ticker": ticker.upper(),
                "period": period,
                "interval": interval,
                "data_points": len(data),
                "data": data
            }
        except Exception as e:
            self.logger.error("historical_fetch_error", ticker=ticker, error=str(e))
            return {"error": str(e)}
    
    async def get_fundamentals(self, ticker: str) -> Dict[str, Any]:
        """Get fundamental financial data."""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            return {
                "ticker": ticker.upper(),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "market_cap": info.get("marketCap"),
                "enterprise_value": info.get("enterpriseValue"),
                "trailing_pe": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "peg_ratio": info.get("pegRatio"),
                "price_to_book": info.get("priceToBook"),
                "price_to_sales": info.get("priceToSalesTrailing12Months"),
                "enterprise_to_revenue": info.get("enterpriseToRevenue"),
                "enterprise_to_ebitda": info.get("enterpriseToEbitda"),
                "profit_margin": info.get("profitMargins"),
                "operating_margin": info.get("operatingMargins"),
                "gross_margin": info.get("grossMargins"),
                "return_on_assets": info.get("returnOnAssets"),
                "return_on_equity": info.get("returnOnEquity"),
                "revenue": info.get("totalRevenue"),
                "revenue_growth": info.get("revenueGrowth"),
                "gross_profit": info.get("grossProfits"),
                "ebitda": info.get("ebitda"),
                "net_income": info.get("netIncomeToCommon"),
                "total_cash": info.get("totalCash"),
                "total_debt": info.get("totalDebt"),
                "debt_to_equity": info.get("debtToEquity"),
                "current_ratio": info.get("currentRatio"),
                "book_value": info.get("bookValue"),
                "free_cash_flow": info.get("freeCashflow"),
                "operating_cash_flow": info.get("operatingCashflow"),
            }
        except Exception as e:
            self.logger.error("fundamentals_fetch_error", ticker=ticker, error=str(e))
            return {"error": str(e)}
    
    async def get_earnings(self, ticker: str) -> Dict[str, Any]:
        """Get earnings data."""
        try:
            stock = yf.Ticker(ticker)
            
            # Get earnings history
            earnings = stock.earnings_history
            quarterly_earnings = stock.quarterly_earnings
            
            return {
                "ticker": ticker.upper(),
                "earnings_history": earnings.to_dict() if earnings is not None and not earnings.empty else None,
                "quarterly_earnings": quarterly_earnings.to_dict() if quarterly_earnings is not None and not quarterly_earnings.empty else None,
            }
        except Exception as e:
            self.logger.error("earnings_fetch_error", ticker=ticker, error=str(e))
            return {"error": str(e)}
