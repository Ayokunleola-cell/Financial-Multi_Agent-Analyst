"""
Report Generation Agent
Creates formatted financial reports and visualizations.
"""
from typing import Any, Dict, List, Optional
from datetime import datetime
import json
from app.agents.base import BaseAgent


class ReportGenerationAgent(BaseAgent):
    """Agent for generating financial reports and visualizations."""
    
    def __init__(self):
        super().__init__("ReportGenerationAgent")
        
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive financial report."""
        try:
            ticker = state.get("ticker")
            market_data = state.get("market_data", {})
            analysis = state.get("analysis", {})
            sentiment = state.get("sentiment", {})
            
            if not ticker:
                state["report"] = {"error": "No ticker symbol provided"}
                return state
            
            await self.log_action("generate_report", {"ticker": ticker})
            
            # Generate report sections
            executive_summary = await self.generate_executive_summary(
                ticker, market_data, analysis, sentiment
            )
            
            market_overview = await self.generate_market_overview(market_data)
            technical_section = await self.generate_technical_section(analysis)
            fundamental_section = await self.generate_fundamental_section(analysis)
            sentiment_section = await self.generate_sentiment_section(sentiment)
            risk_section = await self.generate_risk_section(analysis)
            charts_data = await self.prepare_chart_data(market_data, analysis)
            
            state["report"] = {
                "ticker": ticker,
                "title": f"Financial Analysis Report: {ticker}",
                "generated_at": datetime.utcnow().isoformat(),
                "sections": {
                    "executive_summary": executive_summary,
                    "market_overview": market_overview,
                    "technical_analysis": technical_section,
                    "fundamental_analysis": fundamental_section,
                    "sentiment_analysis": sentiment_section,
                    "risk_assessment": risk_section
                },
                "charts": charts_data,
                "recommendation": analysis.get("recommendation", {}),
                "disclaimer": self._get_disclaimer()
            }
            
            return state
            
        except Exception as e:
            return await self.handle_error(e, state)
    
    async def generate_executive_summary(
        self, 
        ticker: str, 
        market_data: Dict, 
        analysis: Dict, 
        sentiment: Dict
    ) -> Dict[str, Any]:
        """Generate executive summary section."""
        quote = market_data.get("quote", {})
        recommendation = analysis.get("recommendation", {})
        
        current_price = quote.get("price", 0)
        change_pct = ((current_price - quote.get("previous_close", current_price)) / 
                      quote.get("previous_close", 1) * 100) if quote.get("previous_close") else 0
        
        summary_text = f"""
**{quote.get('name', ticker)} ({ticker})**

**Current Price:** ${current_price:,.2f} ({change_pct:+.2f}%)

**Market Cap:** ${quote.get('market_cap', 0):,.0f}

**Recommendation:** {recommendation.get('recommendation', 'N/A')} (Confidence: {recommendation.get('confidence', 'N/A')})

**Key Highlights:**
- Technical Signal: {analysis.get('technical', {}).get('signal', 'N/A')}
- Sentiment: {sentiment.get('overall_label', 'N/A')} ({sentiment.get('overall_sentiment', 0):.2f})
- Risk Level: {analysis.get('risk', {}).get('risk_level', 'N/A')}
"""
        
        return {
            "text": summary_text.strip(),
            "key_metrics": {
                "current_price": current_price,
                "change_percent": round(change_pct, 2),
                "market_cap": quote.get("market_cap"),
                "pe_ratio": quote.get("pe_ratio"),
                "recommendation": recommendation.get("recommendation"),
                "confidence": recommendation.get("confidence"),
                "risk_level": analysis.get("risk", {}).get("risk_level")
            }
        }
    
    async def generate_market_overview(self, market_data: Dict) -> Dict[str, Any]:
        """Generate market overview section."""
        quote = market_data.get("quote", {})
        fundamentals = market_data.get("fundamentals", {})
        
        return {
            "title": "Market Overview",
            "current_trading": {
                "price": quote.get("price"),
                "open": quote.get("open"),
                "high": quote.get("day_high"),
                "low": quote.get("day_low"),
                "volume": quote.get("volume"),
                "avg_volume": quote.get("avg_volume")
            },
            "52_week_range": {
                "high": quote.get("fifty_two_week_high"),
                "low": quote.get("fifty_two_week_low"),
                "current_vs_high": round(
                    (quote.get("price", 0) / quote.get("fifty_two_week_high", 1) - 1) * 100, 1
                ) if quote.get("fifty_two_week_high") else None
            },
            "company_info": {
                "name": quote.get("name"),
                "sector": fundamentals.get("sector"),
                "industry": fundamentals.get("industry"),
                "exchange": quote.get("exchange"),
                "currency": quote.get("currency")
            }
        }
    
    async def generate_technical_section(self, analysis: Dict) -> Dict[str, Any]:
        """Generate technical analysis section."""
        technical = analysis.get("technical", {})
        
        return {
            "title": "Technical Analysis",
            "signal": technical.get("signal", "N/A"),
            "signal_score": technical.get("signal_score", 0),
            "moving_averages": {
                "sma_20": technical.get("sma_20"),
                "sma_50": technical.get("sma_50"),
                "sma_200": technical.get("sma_200"),
                "ema_12": technical.get("ema_12"),
                "ema_26": technical.get("ema_26")
            },
            "momentum_indicators": {
                "rsi": technical.get("rsi"),
                "rsi_signal": technical.get("rsi_signal"),
                "macd": technical.get("macd")
            },
            "volatility": {
                "bollinger_bands": technical.get("bollinger_bands"),
                "atr": technical.get("atr")
            },
            "signal_reasons": technical.get("signal_reasons", []),
            "interpretation": self._interpret_technicals(technical)
        }
    
    def _interpret_technicals(self, technical: Dict) -> str:
        """Generate technical interpretation text."""
        signal = technical.get("signal", "hold")
        rsi = technical.get("rsi")
        
        interpretations = []
        
        if signal in ["strong_buy", "buy"]:
            interpretations.append("Technical indicators suggest bullish momentum.")
        elif signal in ["strong_sell", "sell"]:
            interpretations.append("Technical indicators suggest bearish momentum.")
        else:
            interpretations.append("Technical indicators are mixed, suggesting a neutral stance.")
        
        if rsi:
            if rsi > 70:
                interpretations.append(f"RSI at {rsi:.1f} indicates the stock may be overbought.")
            elif rsi < 30:
                interpretations.append(f"RSI at {rsi:.1f} indicates the stock may be oversold.")
        
        return " ".join(interpretations)
    
    async def generate_fundamental_section(self, analysis: Dict) -> Dict[str, Any]:
        """Generate fundamental analysis section."""
        fundamental = analysis.get("fundamental", {})
        
        return {
            "title": "Fundamental Analysis",
            "overall_score": fundamental.get("overall_score", 0),
            "valuation": fundamental.get("valuation_metrics", {}),
            "profitability": fundamental.get("profitability_metrics", {}),
            "financial_health": fundamental.get("financial_health", {}),
            "growth": fundamental.get("growth_metrics", {}),
            "strengths": fundamental.get("strengths", []),
            "weaknesses": fundamental.get("weaknesses", []),
            "interpretation": self._interpret_fundamentals(fundamental)
        }
    
    def _interpret_fundamentals(self, fundamental: Dict) -> str:
        """Generate fundamental interpretation text."""
        strengths = fundamental.get("strengths", [])
        weaknesses = fundamental.get("weaknesses", [])
        score = fundamental.get("overall_score", 0)
        
        if score > 2:
            base = "Fundamental analysis reveals strong financial health."
        elif score < -2:
            base = "Fundamental analysis reveals concerning financial metrics."
        else:
            base = "Fundamental analysis shows mixed financial metrics."
        
        if strengths:
            base += f" Key strengths include: {', '.join(strengths[:2])}."
        if weaknesses:
            base += f" Areas of concern: {', '.join(weaknesses[:2])}."
        
        return base
    
    async def generate_sentiment_section(self, sentiment: Dict) -> Dict[str, Any]:
        """Generate sentiment analysis section."""
        return {
            "title": "Sentiment Analysis",
            "overall_sentiment": sentiment.get("overall_sentiment", 0),
            "overall_label": sentiment.get("overall_label", "N/A"),
            "news_count": sentiment.get("news_count", 0),
            "distribution": sentiment.get("sentiment_distribution", {}),
            "trending_topics": sentiment.get("trending_topics", []),
            "recent_headlines": [
                {
                    "title": a.get("title"),
                    "source": a.get("source"),
                    "sentiment": a.get("sentiment_label")
                }
                for a in sentiment.get("articles", [])[:5]
            ],
            "interpretation": self._interpret_sentiment(sentiment)
        }
    
    def _interpret_sentiment(self, sentiment: Dict) -> str:
        """Generate sentiment interpretation text."""
        label = sentiment.get("overall_label", "Neutral")
        score = sentiment.get("overall_sentiment", 0)
        
        if label == "Bullish":
            return f"Market sentiment is predominantly positive (score: {score:.2f}), with news coverage generally favorable toward the stock."
        elif label == "Bearish":
            return f"Market sentiment is predominantly negative (score: {score:.2f}), with news coverage expressing concerns about the stock."
        else:
            return f"Market sentiment is neutral (score: {score:.2f}), with mixed coverage in recent news."
    
    async def generate_risk_section(self, analysis: Dict) -> Dict[str, Any]:
        """Generate risk assessment section."""
        risk = analysis.get("risk", {})
        
        return {
            "title": "Risk Assessment",
            "risk_score": risk.get("risk_score", "N/A"),
            "risk_level": risk.get("risk_level", "N/A"),
            "metrics": {
                "annual_volatility": f"{risk.get('annual_volatility', 0):.1f}%",
                "max_drawdown": f"{risk.get('max_drawdown', 0):.1f}%",
                "sharpe_ratio": risk.get("sharpe_ratio", 0),
                "var_95": f"{risk.get('var_95', 0):.2f}%"
            },
            "annual_return": f"{risk.get('annual_return', 0):.1f}%",
            "interpretation": self._interpret_risk(risk)
        }
    
    def _interpret_risk(self, risk: Dict) -> str:
        """Generate risk interpretation text."""
        level = risk.get("risk_level", "Medium")
        sharpe = risk.get("sharpe_ratio", 0)
        
        base = f"The stock has a {level.lower()} risk profile."
        
        if sharpe > 1:
            base += " The risk-adjusted returns (Sharpe ratio) are attractive."
        elif sharpe < 0:
            base += " The risk-adjusted returns are unfavorable."
        
        max_dd = risk.get("max_drawdown", 0)
        if max_dd > 30:
            base += f" Historical maximum drawdown of {max_dd:.1f}% indicates significant downside potential."
        
        return base
    
    async def prepare_chart_data(self, market_data: Dict, analysis: Dict) -> Dict[str, Any]:
        """Prepare data for frontend charts."""
        historical = market_data.get("historical", {})
        technical = analysis.get("technical", {})
        
        # Price chart data
        price_data = historical.get("data", [])
        
        # Prepare OHLC data
        ohlc_data = []
        for point in price_data[-60:]:  # Last 60 days
            ohlc_data.append({
                "date": point.get("date"),
                "open": point.get("open"),
                "high": point.get("high"),
                "low": point.get("low"),
                "close": point.get("close"),
                "volume": point.get("volume")
            })
        
        # Moving averages for overlay
        sma_20 = technical.get("sma_20")
        sma_50 = technical.get("sma_50")
        
        return {
            "price_chart": {
                "type": "candlestick",
                "data": ohlc_data
            },
            "volume_chart": {
                "type": "bar",
                "data": [{"date": p["date"], "volume": p["volume"]} for p in ohlc_data]
            },
            "moving_averages": {
                "sma_20": sma_20,
                "sma_50": sma_50
            },
            "indicators": {
                "rsi": technical.get("rsi"),
                "macd": technical.get("macd")
            }
        }
    
    def _get_disclaimer(self) -> str:
        """Get standard disclaimer text."""
        return """
DISCLAIMER: This report is for informational purposes only and does not constitute financial advice, 
investment recommendations, or an offer to buy or sell securities. The analysis provided is based on 
publicly available data and automated calculations. Past performance is not indicative of future results. 
Investors should conduct their own research and consult with a qualified financial advisor before making 
any investment decisions. The authors and system providers are not liable for any losses resulting from 
the use of this information.
""".strip()
