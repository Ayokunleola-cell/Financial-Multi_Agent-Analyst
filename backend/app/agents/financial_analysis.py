"""
Financial Analysis Agent
Performs quantitative analysis, technical indicators, and valuations.
"""
from typing import Any, Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime
from app.agents.base import BaseAgent


class FinancialAnalysisAgent(BaseAgent):
    """Agent for performing financial analysis."""
    
    def __init__(self):
        super().__init__("FinancialAnalysisAgent")
        
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive financial analysis."""
        try:
            market_data = state.get("market_data", {})
            if not market_data or "error" in market_data:
                state["analysis"] = {"error": "No market data available for analysis"}
                return state
                
            ticker = market_data.get("ticker")
            await self.log_action("perform_analysis", {"ticker": ticker})
            
            # Get data components
            quote = market_data.get("quote", {})
            historical = market_data.get("historical", {})
            fundamentals = market_data.get("fundamentals", {})
            
            # Perform various analyses
            technical = await self.calculate_technical_indicators(historical)
            fundamental_analysis = await self.analyze_fundamentals(fundamentals)
            risk_metrics = await self.calculate_risk_metrics(historical)
            valuation = await self.perform_valuation(fundamentals, quote)
            recommendation = await self.generate_recommendation(
                technical, fundamental_analysis, risk_metrics, valuation
            )
            
            state["analysis"] = {
                "ticker": ticker,
                "technical": technical,
                "fundamental": fundamental_analysis,
                "risk": risk_metrics,
                "valuation": valuation,
                "recommendation": recommendation,
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            return state
            
        except Exception as e:
            return await self.handle_error(e, state)
    
    async def calculate_technical_indicators(self, historical: Dict) -> Dict[str, Any]:
        """Calculate technical indicators from historical data."""
        try:
            if "error" in historical or not historical.get("data"):
                return {"error": "No historical data for technical analysis"}
            
            data = historical["data"]
            df = pd.DataFrame(data)
            
            if df.empty:
                return {"error": "Empty historical data"}
            
            # Ensure close prices are available
            close = df['close'].values
            high = df['high'].values
            low = df['low'].values
            volume = df['volume'].values
            
            # Calculate SMAs
            sma_20 = self._calculate_sma(close, 20)
            sma_50 = self._calculate_sma(close, 50)
            sma_200 = self._calculate_sma(close, 200)
            
            # Calculate EMAs
            ema_12 = self._calculate_ema(close, 12)
            ema_26 = self._calculate_ema(close, 26)
            
            # Calculate RSI
            rsi = self._calculate_rsi(close, 14)
            
            # Calculate MACD
            macd, signal, histogram = self._calculate_macd(close)
            
            # Calculate Bollinger Bands
            bb_upper, bb_middle, bb_lower = self._calculate_bollinger_bands(close, 20)
            
            # Calculate ATR
            atr = self._calculate_atr(high, low, close, 14)
            
            # Current price
            current_price = close[-1] if len(close) > 0 else 0
            
            # Generate signal
            signal_strength = self._generate_signal(
                current_price, sma_20, sma_50, sma_200, rsi, macd
            )
            
            return {
                "current_price": round(current_price, 2),
                "sma_20": round(sma_20, 2) if sma_20 else None,
                "sma_50": round(sma_50, 2) if sma_50 else None,
                "sma_200": round(sma_200, 2) if sma_200 else None,
                "ema_12": round(ema_12, 2) if ema_12 else None,
                "ema_26": round(ema_26, 2) if ema_26 else None,
                "rsi": round(rsi, 2) if rsi else None,
                "rsi_signal": self._rsi_signal(rsi) if rsi else "neutral",
                "macd": {
                    "value": round(macd, 4) if macd else None,
                    "signal": round(signal, 4) if signal else None,
                    "histogram": round(histogram, 4) if histogram else None,
                },
                "bollinger_bands": {
                    "upper": round(bb_upper, 2) if bb_upper else None,
                    "middle": round(bb_middle, 2) if bb_middle else None,
                    "lower": round(bb_lower, 2) if bb_lower else None,
                },
                "atr": round(atr, 2) if atr else None,
                "signal": signal_strength["signal"],
                "signal_score": signal_strength["score"],
                "signal_reasons": signal_strength["reasons"]
            }
            
        except Exception as e:
            self.logger.error("technical_analysis_error", error=str(e))
            return {"error": str(e)}
    
    def _calculate_sma(self, data: np.ndarray, period: int) -> Optional[float]:
        """Calculate Simple Moving Average."""
        if len(data) < period:
            return None
        return float(np.mean(data[-period:]))
    
    def _calculate_ema(self, data: np.ndarray, period: int) -> Optional[float]:
        """Calculate Exponential Moving Average."""
        if len(data) < period:
            return None
        multiplier = 2 / (period + 1)
        ema = data[0]
        for price in data[1:]:
            ema = (price - ema) * multiplier + ema
        return float(ema)
    
    def _calculate_rsi(self, data: np.ndarray, period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index."""
        if len(data) < period + 1:
            return None
        
        deltas = np.diff(data)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return float(rsi)
    
    def _calculate_macd(self, data: np.ndarray) -> tuple:
        """Calculate MACD."""
        if len(data) < 26:
            return None, None, None
        
        ema_12 = self._calculate_ema(data, 12)
        ema_26 = self._calculate_ema(data, 26)
        macd = ema_12 - ema_26
        
        # Signal line (9-day EMA of MACD) - simplified
        signal = macd * 0.8  # Simplified approximation
        histogram = macd - signal
        
        return float(macd), float(signal), float(histogram)
    
    def _calculate_bollinger_bands(self, data: np.ndarray, period: int = 20) -> tuple:
        """Calculate Bollinger Bands."""
        if len(data) < period:
            return None, None, None
        
        sma = np.mean(data[-period:])
        std = np.std(data[-period:])
        
        upper = sma + (2 * std)
        lower = sma - (2 * std)
        
        return float(upper), float(sma), float(lower)
    
    def _calculate_atr(self, high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> Optional[float]:
        """Calculate Average True Range."""
        if len(high) < period + 1:
            return None
        
        tr_list = []
        for i in range(1, len(high)):
            tr = max(
                high[i] - low[i],
                abs(high[i] - close[i-1]),
                abs(low[i] - close[i-1])
            )
            tr_list.append(tr)
        
        return float(np.mean(tr_list[-period:]))
    
    def _rsi_signal(self, rsi: float) -> str:
        """Generate RSI signal."""
        if rsi >= 70:
            return "overbought"
        elif rsi <= 30:
            return "oversold"
        return "neutral"
    
    def _generate_signal(self, price: float, sma_20: float, sma_50: float, sma_200: float, rsi: float, macd: float) -> Dict:
        """Generate trading signal based on indicators."""
        score = 0
        reasons = []
        
        # Trend analysis
        if sma_20 and sma_50:
            if price > sma_20 > sma_50:
                score += 2
                reasons.append("Price above SMA 20 and 50 (bullish trend)")
            elif price < sma_20 < sma_50:
                score -= 2
                reasons.append("Price below SMA 20 and 50 (bearish trend)")
        
        # Long-term trend
        if sma_200:
            if price > sma_200:
                score += 1
                reasons.append("Price above SMA 200 (long-term bullish)")
            else:
                score -= 1
                reasons.append("Price below SMA 200 (long-term bearish)")
        
        # RSI analysis
        if rsi:
            if rsi < 30:
                score += 2
                reasons.append(f"RSI at {rsi:.1f} (oversold, potential reversal)")
            elif rsi > 70:
                score -= 2
                reasons.append(f"RSI at {rsi:.1f} (overbought, potential pullback)")
            elif 40 <= rsi <= 60:
                reasons.append(f"RSI at {rsi:.1f} (neutral)")
        
        # MACD analysis
        if macd:
            if macd > 0:
                score += 1
                reasons.append("MACD positive (bullish momentum)")
            else:
                score -= 1
                reasons.append("MACD negative (bearish momentum)")
        
        # Determine signal
        if score >= 3:
            signal = "strong_buy"
        elif score >= 1:
            signal = "buy"
        elif score <= -3:
            signal = "strong_sell"
        elif score <= -1:
            signal = "sell"
        else:
            signal = "hold"
        
        return {"signal": signal, "score": score, "reasons": reasons}
    
    async def analyze_fundamentals(self, fundamentals: Dict) -> Dict[str, Any]:
        """Analyze fundamental metrics."""
        if "error" in fundamentals:
            return {"error": fundamentals["error"]}
        
        analysis = {
            "valuation_metrics": {},
            "profitability_metrics": {},
            "financial_health": {},
            "growth_metrics": {},
            "overall_score": 0,
            "strengths": [],
            "weaknesses": []
        }
        
        # Valuation analysis
        pe = fundamentals.get("trailing_pe")
        pb = fundamentals.get("price_to_book")
        ps = fundamentals.get("price_to_sales")
        
        analysis["valuation_metrics"] = {
            "pe_ratio": pe,
            "pb_ratio": pb,
            "ps_ratio": ps,
            "peg_ratio": fundamentals.get("peg_ratio")
        }
        
        if pe:
            if pe < 15:
                analysis["strengths"].append(f"Low P/E ratio ({pe:.1f}) - potentially undervalued")
                analysis["overall_score"] += 1
            elif pe > 30:
                analysis["weaknesses"].append(f"High P/E ratio ({pe:.1f}) - potentially overvalued")
                analysis["overall_score"] -= 1
        
        # Profitability analysis
        profit_margin = fundamentals.get("profit_margin")
        roe = fundamentals.get("return_on_equity")
        roa = fundamentals.get("return_on_assets")
        
        analysis["profitability_metrics"] = {
            "profit_margin": profit_margin,
            "return_on_equity": roe,
            "return_on_assets": roa,
            "gross_margin": fundamentals.get("gross_margin"),
            "operating_margin": fundamentals.get("operating_margin")
        }
        
        if roe and roe > 0.15:
            analysis["strengths"].append(f"Strong ROE ({roe*100:.1f}%)")
            analysis["overall_score"] += 1
        
        if profit_margin and profit_margin > 0.10:
            analysis["strengths"].append(f"Healthy profit margin ({profit_margin*100:.1f}%)")
            analysis["overall_score"] += 1
        
        # Financial health
        debt_to_equity = fundamentals.get("debt_to_equity")
        current_ratio = fundamentals.get("current_ratio")
        
        analysis["financial_health"] = {
            "debt_to_equity": debt_to_equity,
            "current_ratio": current_ratio,
            "total_cash": fundamentals.get("total_cash"),
            "total_debt": fundamentals.get("total_debt"),
            "free_cash_flow": fundamentals.get("free_cash_flow")
        }
        
        if debt_to_equity:
            if debt_to_equity < 50:
                analysis["strengths"].append("Low debt levels")
                analysis["overall_score"] += 1
            elif debt_to_equity > 150:
                analysis["weaknesses"].append("High debt levels")
                analysis["overall_score"] -= 1
        
        if current_ratio:
            if current_ratio > 1.5:
                analysis["strengths"].append("Strong liquidity")
                analysis["overall_score"] += 1
            elif current_ratio < 1:
                analysis["weaknesses"].append("Weak liquidity")
                analysis["overall_score"] -= 1
        
        # Growth analysis
        revenue_growth = fundamentals.get("revenue_growth")
        analysis["growth_metrics"] = {
            "revenue_growth": revenue_growth,
            "earnings_growth": None  # Would need historical data
        }
        
        if revenue_growth:
            if revenue_growth > 0.10:
                analysis["strengths"].append(f"Strong revenue growth ({revenue_growth*100:.1f}%)")
                analysis["overall_score"] += 1
            elif revenue_growth < 0:
                analysis["weaknesses"].append("Declining revenue")
                analysis["overall_score"] -= 1
        
        return analysis
    
    async def calculate_risk_metrics(self, historical: Dict) -> Dict[str, Any]:
        """Calculate risk metrics."""
        if "error" in historical or not historical.get("data"):
            return {"error": "No historical data for risk analysis"}
        
        data = historical["data"]
        df = pd.DataFrame(data)
        
        if df.empty or len(df) < 30:
            return {"error": "Insufficient data for risk analysis"}
        
        close = df['close'].values
        
        # Calculate returns
        returns = np.diff(close) / close[:-1]
        
        # Volatility (annualized)
        daily_volatility = np.std(returns)
        annual_volatility = daily_volatility * np.sqrt(252)
        
        # Maximum drawdown
        cumulative = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (running_max - cumulative) / running_max
        max_drawdown = np.max(drawdown)
        
        # Sharpe Ratio (assuming 2% risk-free rate)
        risk_free_rate = 0.02
        annual_return = (close[-1] / close[0]) ** (252 / len(close)) - 1
        sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
        
        # Value at Risk (95%)
        var_95 = np.percentile(returns, 5)
        
        # Risk score (1-10, 10 being highest risk)
        risk_score = min(10, max(1, int(annual_volatility * 20)))
        
        return {
            "daily_volatility": round(daily_volatility * 100, 2),
            "annual_volatility": round(annual_volatility * 100, 2),
            "max_drawdown": round(max_drawdown * 100, 2),
            "sharpe_ratio": round(sharpe_ratio, 2),
            "var_95": round(var_95 * 100, 2),
            "risk_score": risk_score,
            "risk_level": "High" if risk_score >= 7 else "Medium" if risk_score >= 4 else "Low",
            "annual_return": round(annual_return * 100, 2)
        }
    
    async def perform_valuation(self, fundamentals: Dict, quote: Dict) -> Dict[str, Any]:
        """Perform basic valuation analysis."""
        valuation = {
            "current_price": quote.get("price"),
            "market_cap": fundamentals.get("market_cap"),
            "enterprise_value": fundamentals.get("enterprise_value"),
            "book_value_per_share": fundamentals.get("book_value"),
        }
        
        # Simple DCF estimate (very simplified)
        fcf = fundamentals.get("free_cash_flow")
        if fcf and fcf > 0:
            # Assume 8% discount rate, 3% terminal growth
            discount_rate = 0.08
            terminal_growth = 0.03
            terminal_value = fcf * (1 + terminal_growth) / (discount_rate - terminal_growth)
            # 5-year projection with 5% growth
            projected_value = sum([fcf * (1.05 ** i) / (1.08 ** i) for i in range(1, 6)])
            intrinsic_value = projected_value + (terminal_value / (1.08 ** 5))
            
            shares = fundamentals.get("market_cap", 1) / quote.get("price", 1) if quote.get("price") else None
            if shares:
                fair_value_per_share = intrinsic_value / shares
                valuation["dcf_fair_value"] = round(fair_value_per_share, 2)
                valuation["upside_potential"] = round(
                    ((fair_value_per_share / quote.get("price", 1)) - 1) * 100, 1
                ) if quote.get("price") else None
        
        return valuation
    
    async def generate_recommendation(
        self, 
        technical: Dict, 
        fundamental: Dict, 
        risk: Dict, 
        valuation: Dict
    ) -> Dict[str, Any]:
        """Generate overall investment recommendation."""
        
        scores = {
            "technical": 0,
            "fundamental": 0,
            "risk": 0,
            "valuation": 0
        }
        
        # Technical score
        tech_signal = technical.get("signal", "hold")
        if tech_signal == "strong_buy":
            scores["technical"] = 2
        elif tech_signal == "buy":
            scores["technical"] = 1
        elif tech_signal == "sell":
            scores["technical"] = -1
        elif tech_signal == "strong_sell":
            scores["technical"] = -2
        
        # Fundamental score
        scores["fundamental"] = fundamental.get("overall_score", 0)
        
        # Risk-adjusted score
        risk_score = risk.get("risk_score", 5)
        sharpe = risk.get("sharpe_ratio", 0)
        if sharpe > 1:
            scores["risk"] = 1
        elif sharpe < 0:
            scores["risk"] = -1
        
        # Valuation score
        upside = valuation.get("upside_potential", 0)
        if upside and upside > 20:
            scores["valuation"] = 2
        elif upside and upside > 0:
            scores["valuation"] = 1
        elif upside and upside < -20:
            scores["valuation"] = -2
        elif upside and upside < 0:
            scores["valuation"] = -1
        
        # Overall score
        total_score = sum(scores.values())
        
        if total_score >= 4:
            recommendation = "Strong Buy"
            confidence = "High"
        elif total_score >= 2:
            recommendation = "Buy"
            confidence = "Moderate"
        elif total_score <= -4:
            recommendation = "Strong Sell"
            confidence = "High"
        elif total_score <= -2:
            recommendation = "Sell"
            confidence = "Moderate"
        else:
            recommendation = "Hold"
            confidence = "Low"
        
        return {
            "recommendation": recommendation,
            "confidence": confidence,
            "total_score": total_score,
            "component_scores": scores,
            "key_factors": technical.get("signal_reasons", []) + 
                          fundamental.get("strengths", [])[:2] + 
                          fundamental.get("weaknesses", [])[:2],
            "risk_warning": f"Risk Level: {risk.get('risk_level', 'Unknown')} (Score: {risk.get('risk_score', 'N/A')}/10)"
        }
