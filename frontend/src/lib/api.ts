/**
 * API Client for Financial Multi-Agent System
 */

const API_BASE_URL = '/api/v1';

// Token management
let accessToken: string | null = null;

export const setToken = (token: string) => {
  accessToken = token;
  if (typeof window !== 'undefined') {
    localStorage.setItem('access_token', token);
  }
};

export const getToken = (): string | null => {
  if (accessToken) return accessToken;
  if (typeof window !== 'undefined') {
    return localStorage.getItem('access_token');
  }
  return null;
};

export const clearToken = () => {
  accessToken = null;
  if (typeof window !== 'undefined') {
    localStorage.removeItem('access_token');
  }
};

// API request helper
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();

  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...(token && { Authorization: `Bearer ${token}` }),
    ...options.headers,
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401) {
      clearToken();
      if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
        window.location.href = '/login';
      }
    }
    const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
    throw new Error(error.detail || `HTTP error! status: ${response.status}`);
  }

  return response.json();
}

// Auth API
export const auth = {
  register: (data: { email: string; password: string; full_name?: string; company?: string }) =>
    apiRequest<{ id: number; email: string }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  login: async (email: string, password: string) => {
    const response = await apiRequest<{ access_token: string; token_type: string; expires_in: number }>(
      '/auth/login',
      {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      }
    );
    setToken(response.access_token);
    return response;
  },

  me: () => apiRequest<{ id: number; email: string; full_name: string; company: string }>('/auth/me'),

  logout: () => {
    clearToken();
  },
};

// Query API
export const query = {
  execute: (data: { query: string; ticker?: string; date_range?: string }) =>
    apiRequest<QueryResult>('/query', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  history: (limit = 20, offset = 0) =>
    apiRequest<QueryResult[]>(`/query/history?limit=${limit}&offset=${offset}`),

  get: (id: number) => apiRequest<QueryResult>(`/query/${id}`),
};

// Market Data API
export const marketData = {
  get: (ticker: string) => apiRequest<MarketDataResult>(`/market-data/${ticker}`),

  quote: (ticker: string) => apiRequest<StockQuote>(`/market-data/${ticker}/quote`),

  historical: (ticker: string, period = '1y', interval = '1d') =>
    apiRequest<HistoricalData>(`/market-data/${ticker}/historical?period=${period}&interval=${interval}`),

  fundamentals: (ticker: string) => apiRequest<FundamentalsData>(`/market-data/${ticker}/fundamentals`),
};

// News API
export const news = {
  get: (ticker: string) => apiRequest<SentimentResult>(`/news/${ticker}`),

  analyzeText: (text: string) =>
    apiRequest<{ text: string; sentiment: SentimentScore }>('/news/analyze-text', {
      method: 'POST',
      body: JSON.stringify(text),
    }),
};

// Watchlist API
export const watchlist = {
  list: () => apiRequest<Watchlist[]>('/watchlist'),

  create: (name: string, tickers: string[] = []) =>
    apiRequest<Watchlist>('/watchlist', {
      method: 'POST',
      body: JSON.stringify({ name, tickers }),
    }),

  get: (id: number) => apiRequest<Watchlist>(`/watchlist/${id}`),

  getQuotes: (id: number) => apiRequest<WatchlistQuotes>(`/watchlist/${id}/quotes`),

  update: (id: number, data: { name?: string; tickers?: string[] }) =>
    apiRequest<Watchlist>(`/watchlist/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  addTicker: (id: number, ticker: string) =>
    apiRequest<{ message: string; tickers: string[] }>(`/watchlist/${id}/add/${ticker}`, {
      method: 'POST',
    }),

  removeTicker: (id: number, ticker: string) =>
    apiRequest<{ message: string; tickers: string[] }>(`/watchlist/${id}/remove/${ticker}`, {
      method: 'DELETE',
    }),

  delete: (id: number) =>
    apiRequest<void>(`/watchlist/${id}`, { method: 'DELETE' }),
};

// Types
export interface QueryResult {
  id: number;
  status: string;
  ticker?: string;
  summary?: string;
  execution_time?: number;
  market_data?: MarketDataResult;
  analysis?: AnalysisResult;
  sentiment?: SentimentResult;
  report?: ReportResult;
  created_at: string;
  completed_at?: string;
}

export interface MarketDataResult {
  ticker: string;
  quote: StockQuote;
  historical: HistoricalData;
  fundamentals: FundamentalsData;
  fetched_at: string;
}

export interface StockQuote {
  ticker: string;
  name: string;
  price: number;
  previous_close: number;
  open: number;
  day_high: number;
  day_low: number;
  volume: number;
  avg_volume: number;
  market_cap: number;
  pe_ratio?: number;
  eps?: number;
  dividend_yield?: number;
  fifty_two_week_high?: number;
  fifty_two_week_low?: number;
  beta?: number;
  currency: string;
  exchange?: string;
}

export interface HistoricalData {
  ticker: string;
  period: string;
  interval: string;
  data_points: number;
  data: PricePoint[];
}

export interface PricePoint {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface FundamentalsData {
  ticker: string;
  sector?: string;
  industry?: string;
  market_cap?: number;
  trailing_pe?: number;
  forward_pe?: number;
  price_to_book?: number;
  profit_margin?: number;
  return_on_equity?: number;
  return_on_assets?: number;
  debt_to_equity?: number;
  revenue?: number;
  revenue_growth?: number;
  free_cash_flow?: number;
}

export interface AnalysisResult {
  ticker: string;
  technical: TechnicalResult;
  fundamental: FundamentalResult;
  risk: RiskResult;
  recommendation: RecommendationResult;
  analyzed_at: string;
}

export interface TechnicalResult {
  current_price: number;
  sma_20?: number;
  sma_50?: number;
  sma_200?: number;
  rsi?: number;
  rsi_signal?: string;
  macd?: { value: number; signal: number; histogram: number };
  bollinger_bands?: { upper: number; middle: number; lower: number };
  signal: string;
  signal_score: number;
  signal_reasons: string[];
}

export interface FundamentalResult {
  overall_score: number;
  valuation_metrics: Record<string, number>;
  profitability_metrics: Record<string, number>;
  financial_health: Record<string, number>;
  strengths: string[];
  weaknesses: string[];
}

export interface RiskResult {
  daily_volatility: number;
  annual_volatility: number;
  max_drawdown: number;
  sharpe_ratio: number;
  var_95: number;
  risk_score: number;
  risk_level: string;
  annual_return: number;
}

export interface RecommendationResult {
  recommendation: string;
  confidence: string;
  total_score: number;
  component_scores: Record<string, number>;
  key_factors: string[];
  risk_warning: string;
}

export interface SentimentResult {
  ticker: string;
  overall_sentiment: number;
  overall_label: string;
  news_count: number;
  articles: NewsArticle[];
  trending_topics: string[];
  sentiment_distribution: { positive: number; neutral: number; negative: number };
  analyzed_at: string;
}

export interface NewsArticle {
  title: string;
  description?: string;
  url: string;
  source: string;
  published_at: string;
  sentiment_score: number;
  sentiment_label: string;
}

export interface SentimentScore {
  compound: number;
  label: string;
  positive: number;
  negative: number;
  neutral: number;
}

export interface ReportResult {
  ticker: string;
  title: string;
  generated_at: string;
  sections: Record<string, any>;
  charts: Record<string, any>;
  recommendation: RecommendationResult;
  disclaimer: string;
}

export interface Watchlist {
  id: number;
  name: string;
  tickers: string[];
  created_at: string;
  updated_at: string;
}


export interface WatchlistQuotes {
  watchlist_id: number;
  name: string;
  quotes: StockQuote[];
}

// Users API
export const users = {
  list: (limit = 20, offset = 0) =>
    apiRequest<UserListResponse>(`/users?limit=${limit}&offset=${offset}`),

  invite: (data: { email: string; full_name: string; role: string }) =>
    apiRequest<UserResponse>('/users/invite', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
};

export interface UserResponse {
  id: number;
  email: string;
  full_name?: string;
  role: string;
  is_active: boolean;
  organization_id?: number;
}

export interface UserListResponse {
  items: UserResponse[];
  total: number;
}
