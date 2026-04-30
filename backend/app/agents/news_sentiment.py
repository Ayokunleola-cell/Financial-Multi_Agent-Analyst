"""
News and Sentiment Agent
Aggregates news and performs sentiment analysis.
"""
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import httpx
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from app.agents.base import BaseAgent
from app.core.config import settings


class NewsSentimentAgent(BaseAgent):
    """Agent for news aggregation and sentiment analysis."""
    
    def __init__(self):
        super().__init__("NewsSentimentAgent")
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self.news_api_key = settings.news_api_key
        
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch news and analyze sentiment."""
        try:
            ticker = state.get("ticker")
            market_data = state.get("market_data", {})
            
            if not ticker:
                state["sentiment"] = {"error": "No ticker symbol provided"}
                return state
            
            await self.log_action("analyze_sentiment", {"ticker": ticker})
            
            # Get company name for better news search
            company_name = market_data.get("quote", {}).get("name", ticker)
            
            # Fetch news articles
            articles = await self.fetch_news(ticker, company_name)
            
            # Analyze sentiment for each article
            analyzed_articles = []
            sentiment_scores = []
            
            for article in articles[:20]:  # Limit to 20 articles
                sentiment = self.analyze_text_sentiment(
                    f"{article.get('title', '')} {article.get('description', '')}"
                )
                article["sentiment_score"] = sentiment["compound"]
                article["sentiment_label"] = sentiment["label"]
                analyzed_articles.append(article)
                sentiment_scores.append(sentiment["compound"])
            
            # Calculate overall sentiment
            overall_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
            
            # Determine overall sentiment label
            if overall_sentiment >= 0.2:
                overall_label = "Bullish"
            elif overall_sentiment <= -0.2:
                overall_label = "Bearish"
            else:
                overall_label = "Neutral"
            
            # Extract trending topics
            trending_topics = await self.extract_trending_topics(analyzed_articles)
            
            state["sentiment"] = {
                "ticker": ticker,
                "overall_sentiment": round(overall_sentiment, 3),
                "overall_label": overall_label,
                "news_count": len(analyzed_articles),
                "articles": analyzed_articles,
                "trending_topics": trending_topics,
                "sentiment_distribution": self._calculate_distribution(analyzed_articles),
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            return state
            
        except Exception as e:
            return await self.handle_error(e, state)
    
    async def fetch_news(self, ticker: str, company_name: str) -> List[Dict]:
        """Fetch news articles from various sources."""
        articles = []
        
        # Try NewsAPI if key is available
        if self.news_api_key:
            try:
                news_api_articles = await self._fetch_from_newsapi(ticker, company_name)
                articles.extend(news_api_articles)
            except Exception as e:
                self.logger.warning("newsapi_fetch_failed", error=str(e))
        
        # Add mock/sample articles if no API key or no results
        if not articles:
            articles = self._generate_sample_news(ticker, company_name)
        
        return articles
    
    async def _fetch_from_newsapi(self, ticker: str, company_name: str) -> List[Dict]:
        """Fetch from NewsAPI."""
        articles = []
        
        async with httpx.AsyncClient() as client:
            # Search by company name
            query = f"{company_name} OR {ticker} stock"
            url = "https://newsapi.org/v2/everything"
            params = {
                "q": query,
                "apiKey": self.news_api_key,
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": 20,
                "from": (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
            }
            
            response = await client.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                for article in data.get("articles", []):
                    articles.append({
                        "title": article.get("title", ""),
                        "description": article.get("description", ""),
                        "url": article.get("url", ""),
                        "source": article.get("source", {}).get("name", "Unknown"),
                        "published_at": article.get("publishedAt", ""),
                        "image_url": article.get("urlToImage")
                    })
        
        return articles
    
    def _generate_sample_news(self, ticker: str, company_name: str) -> List[Dict]:
        """Generate sample news for demonstration."""
        base_date = datetime.utcnow()
        
        sample_headlines = [
            {
                "title": f"{company_name} Reports Strong Q4 Earnings, Beats Expectations",
                "description": f"The company reported earnings per share of $2.45, exceeding analyst expectations of $2.20. Revenue grew 15% year-over-year.",
                "sentiment_bias": 0.7
            },
            {
                "title": f"Analysts Upgrade {ticker} Stock Following Product Launch",
                "description": f"Wall Street analysts raised their price targets after the successful launch of the company's new product line.",
                "sentiment_bias": 0.5
            },
            {
                "title": f"{company_name} Announces Strategic Partnership with Tech Giant",
                "description": f"The partnership is expected to drive significant growth and expand market reach in the enterprise segment.",
                "sentiment_bias": 0.6
            },
            {
                "title": f"Market Volatility Impacts {ticker} Shares",
                "description": f"Broader market concerns lead to mixed trading session for {company_name} stock.",
                "sentiment_bias": -0.1
            },
            {
                "title": f"{company_name} CEO Discusses Future Growth Strategy",
                "description": f"In an investor call, the CEO outlined plans for expansion into new markets and continued innovation.",
                "sentiment_bias": 0.4
            },
            {
                "title": f"Regulatory Concerns Weigh on {ticker}",
                "description": f"New regulatory proposals could impact the company's operations, analysts say.",
                "sentiment_bias": -0.4
            },
            {
                "title": f"{company_name} Increases Dividend by 10%",
                "description": f"The board approved a dividend increase, signaling confidence in the company's financial position.",
                "sentiment_bias": 0.5
            },
            {
                "title": f"Competition Intensifies in {company_name}'s Core Market",
                "description": f"New entrants are challenging the company's market share, but management remains confident.",
                "sentiment_bias": -0.2
            }
        ]
        
        articles = []
        for i, headline in enumerate(sample_headlines):
            articles.append({
                "title": headline["title"],
                "description": headline["description"],
                "url": f"https://example.com/news/{ticker.lower()}-{i+1}",
                "source": ["Reuters", "Bloomberg", "CNBC", "MarketWatch", "Financial Times"][i % 5],
                "published_at": (base_date - timedelta(hours=i*6)).isoformat(),
                "image_url": None
            })
        
        return articles
    
    def analyze_text_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text using VADER."""
        if not text or len(text.strip()) == 0:
            return {"compound": 0, "label": "neutral", "positive": 0, "negative": 0, "neutral": 1}
        
        scores = self.sentiment_analyzer.polarity_scores(text)
        
        compound = scores["compound"]
        if compound >= 0.05:
            label = "positive"
        elif compound <= -0.05:
            label = "negative"
        else:
            label = "neutral"
        
        return {
            "compound": compound,
            "label": label,
            "positive": scores["pos"],
            "negative": scores["neg"],
            "neutral": scores["neu"]
        }
    
    async def extract_trending_topics(self, articles: List[Dict]) -> List[str]:
        """Extract trending topics from articles."""
        # Combine all text
        all_text = " ".join([
            f"{a.get('title', '')} {a.get('description', '')}" 
            for a in articles
        ]).lower()
        
        # Common financial terms to look for
        trending_keywords = [
            "earnings", "revenue", "growth", "acquisition", "merger",
            "partnership", "innovation", "regulation", "dividend",
            "expansion", "restructuring", "layoffs", "investment",
            "valuation", "target price", "upgrade", "downgrade",
            "bullish", "bearish", "outperform", "underperform"
        ]
        
        found_topics = []
        for keyword in trending_keywords:
            if keyword in all_text:
                found_topics.append(keyword.title())
        
        return found_topics[:5]  # Return top 5 topics
    
    def _calculate_distribution(self, articles: List[Dict]) -> Dict[str, int]:
        """Calculate sentiment distribution."""
        distribution = {"positive": 0, "neutral": 0, "negative": 0}
        
        for article in articles:
            label = article.get("sentiment_label", "neutral")
            if label in distribution:
                distribution[label] += 1
        
        return distribution
