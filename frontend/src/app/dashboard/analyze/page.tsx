'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import ReactMarkdown from 'react-markdown';
import { query, type QueryResult } from '@/lib/api';
import { formatCurrency, formatPercent, formatNumber } from '@/lib/utils';

// SVG Icons
const Icons = {
    search: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="11" cy="11" r="8" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M21 21l-4.35-4.35" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    lightbulb: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M9 18h6M10 22h4M12 2v1M4.22 4.22l.71.71M1 12h2M19.78 4.22l-.71.71M23 12h-2M8.05 17.95l-.71.71M15.95 17.95l.71.71" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 6a6 6 0 00-3.79 10.64L8 17h8l-.21-.36A6 6 0 0012 6z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alert: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 8v4M12 16h.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M20 6L9 17l-5-5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    warning: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

function AnalyzeContent() {
    const searchParams = useSearchParams();
    const initialTicker = searchParams.get('ticker') || '';

    const [ticker, setTicker] = useState(initialTicker);
    const [queryText, setQueryText] = useState('');
    const [result, setResult] = useState<QueryResult | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        if (initialTicker) {
            handleAnalyze(initialTicker);
        }
    }, [initialTicker]);

    const handleAnalyze = async (tickerSymbol?: string) => {
        const targetTicker = tickerSymbol || ticker;
        if (!targetTicker && !queryText) {
            setError('Please enter a ticker symbol or query');
            return;
        }

        setLoading(true);
        setError('');
        setResult(null);

        try {
            const analysisResult = await query.execute({
                query: queryText || `Analyze ${targetTicker} stock with comprehensive analysis`,
                ticker: targetTicker || undefined,
            });
            setResult(analysisResult);
        } catch (err: any) {
            setError(err.message || 'Analysis failed');
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        handleAnalyze();
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ marginBottom: '32px' }}>
                <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Stock Analysis</h1>
                <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Get AI-powered insights for any stock</p>
            </div>

            {/* Search Form */}
            <div className="card" style={{ marginBottom: '32px' }}>
                <form onSubmit={handleSubmit}>
                    <div style={{ display: 'grid', gridTemplateColumns: '160px 1fr', gap: '16px', marginBottom: '20px' }}>
                        <div>
                            <label style={{ display: 'block', fontSize: '13px', fontWeight: 500, color: '#e2e8f0', marginBottom: '8px' }}>
                                Stock Ticker
                            </label>
                            <input
                                type="text"
                                value={ticker}
                                onChange={(e) => setTicker(e.target.value.toUpperCase())}
                                placeholder="AAPL"
                                className="input"
                                style={{ fontSize: '13px', fontWeight: 600, textAlign: 'center', letterSpacing: '0.05em' }}
                            />
                        </div>
                        <div>
                            <label style={{ display: 'block', fontSize: '13px', fontWeight: 500, color: '#e2e8f0', marginBottom: '8px' }}>
                                Custom Query (Optional)
                            </label>
                            <input
                                type="text"
                                value={queryText}
                                onChange={(e) => setQueryText(e.target.value)}
                                placeholder="E.g., Analyze Apple stock with sentiment and technical analysis"
                                className="input"
                            />
                        </div>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                            <span style={{ fontSize: '13px', color: '#64748b' }}>Popular:</span>
                            {['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'NVDA'].map(t => (
                                <button
                                    key={t}
                                    type="button"
                                    onClick={() => { setTicker(t); handleAnalyze(t); }}
                                    style={{
                                        padding: '6px 12px',
                                        borderRadius: '8px',
                                        background: 'rgba(255,255,255,0.04)',
                                        border: '1px solid rgba(255,255,255,0.06)',
                                        color: '#e2e8f0',
                                        fontSize: '13px',
                                        fontWeight: 500,
                                        cursor: 'pointer'
                                    }}
                                >
                                    {t}
                                </button>
                            ))}
                        </div>
                        <button type="submit" disabled={loading} className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            {loading ? (
                                <>
                                    <svg className="animate-spin" width="18" height="18" viewBox="0 0 24 24" fill="none">
                                        <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" strokeOpacity="0.25" />
                                        <path d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" fill="currentColor" fillOpacity="0.75" />
                                    </svg>
                                    Analyzing...
                                </>
                            ) : (
                                <>
                                    {Icons.search}
                                    Run Analysis
                                </>
                            )}
                        </button>
                    </div>
                </form>
            </div>

            {/* Error */}
            {error && (
                <div className="card" style={{
                    background: 'rgba(239, 68, 68, 0.1)',
                    border: '1px solid rgba(239, 68, 68, 0.2)',
                    marginBottom: '32px'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px', color: '#ef4444' }}>
                        {Icons.alert}
                        <div>
                            <div style={{ fontSize: '13px', fontWeight: 600 }}>Analysis Failed</div>
                            <div style={{ fontSize: '13px', opacity: 0.8 }}>{error}</div>
                        </div>
                    </div>
                </div>
            )}

            {/* Loading */}
            {loading && (
                <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
                    <div>
                        <div className="card" style={{ marginBottom: '24px' }}>
                            <div className="skeleton" style={{ height: '32px', width: '120px', marginBottom: '16px' }}></div>
                            <div className="skeleton" style={{ height: '48px', width: '180px', marginBottom: '16px' }}></div>
                            <div className="skeleton" style={{ height: '20px', width: '200px' }}></div>
                        </div>
                        <div className="card">
                            <div className="skeleton" style={{ height: '24px', width: '160px', marginBottom: '24px' }}></div>
                            <div className="skeleton" style={{ height: '200px', width: '100%' }}></div>
                        </div>
                    </div>
                    <div>
                        <div className="card" style={{ marginBottom: '16px' }}>
                            <div className="skeleton" style={{ height: '100px', width: '100%' }}></div>
                        </div>
                        <div className="card" style={{ marginBottom: '16px' }}>
                            <div className="skeleton" style={{ height: '100px', width: '100%' }}></div>
                        </div>
                        <div className="card">
                            <div className="skeleton" style={{ height: '100px', width: '100%' }}></div>
                        </div>
                    </div>
                </div>
            )}

            {/* Results */}
            {result && !loading && (
                <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
                    {/* Main Content */}
                    <div>
                        {/* Stock Header */}
                        {result.market_data?.quote && (
                            <div className="card" style={{ marginBottom: '24px' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
                                    <div>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '4px' }}>
                                            <span style={{ fontSize: '14px', fontWeight: 700, color: 'white' }}>{result.market_data.quote.ticker}</span>
                                            {(() => {
                                                const change = result.market_data.quote.previous_close
                                                    ? ((result.market_data.quote.price - result.market_data.quote.previous_close) / result.market_data.quote.previous_close) * 100
                                                    : 0;
                                                return (
                                                    <span className={change >= 0 ? 'badge badge-success' : 'badge badge-danger'}>
                                                        {change >= 0 ? '↑' : '↓'} {Math.abs(change).toFixed(2)}%
                                                    </span>
                                                );
                                            })()}
                                        </div>
                                        <div style={{ fontSize: '13px', color: '#64748b' }}>{result.market_data.quote.name}</div>
                                    </div>
                                    <div style={{ textAlign: 'right' }}>
                                        <div style={{ fontSize: '13px', fontWeight: 700, color: 'white' }}>{formatCurrency(result.market_data.quote.price)}</div>
                                    </div>
                                </div>

                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
                                    {[
                                        { label: 'Open', value: formatCurrency(result.market_data.quote.open) },
                                        { label: 'High', value: formatCurrency(result.market_data.quote.day_high) },
                                        { label: 'Low', value: formatCurrency(result.market_data.quote.day_low) },
                                        { label: 'Volume', value: formatNumber(result.market_data.quote.volume) },
                                    ].map((item, i) => (
                                        <div key={i} className="metric-card">
                                            <div className="metric-label">{item.label}</div>
                                            <div className="metric-value" style={{ fontSize: '13px' }}>{item.value}</div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Summary */}
                        {result.summary && (
                            <div className="card" style={{ marginBottom: '24px' }}>
                                <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: '0 0 16px 0' }}>Executive Summary</h2>
                                <div style={{ fontSize: '13px', color: '#cbd5e1', lineHeight: 1.7 }} className="markdown-content">
                                    <ReactMarkdown
                                        components={{
                                            strong: ({ children }) => <strong style={{ color: '#38bdf8', fontWeight: 600 }}>{children}</strong>,
                                            p: ({ children }) => <p style={{ marginBottom: '12px' }}>{children}</p>,
                                            ul: ({ children }) => <ul style={{ margin: '12px 0', paddingLeft: '20px' }}>{children}</ul>,
                                            li: ({ children }) => <li style={{ marginBottom: '6px' }}>{children}</li>,
                                        }}
                                    >
                                        {result.summary}
                                    </ReactMarkdown>
                                </div>
                            </div>
                        )}

                        {/* Technical Analysis */}
                        {result.analysis?.technical && (
                            <div className="card" style={{ marginBottom: '24px' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                                    <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>Technical Analysis</h2>
                                    <span className={`badge ${result.analysis.technical.signal?.includes('buy') ? 'badge-success' : result.analysis.technical.signal?.includes('sell') ? 'badge-danger' : 'badge-warning'}`}>
                                        {result.analysis.technical.signal?.replace('_', ' ').toUpperCase()}
                                    </span>
                                </div>

                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
                                    <div className="metric-card" style={{ textAlign: 'center' }}>
                                        <div className="metric-label">RSI (14)</div>
                                        <div className="metric-value" style={{ color: (result.analysis.technical.rsi ?? 0) > 70 ? '#ef4444' : (result.analysis.technical.rsi ?? 0) < 30 ? '#22c55e' : 'white' }}>
                                            {result.analysis.technical.rsi?.toFixed(1)}
                                        </div>
                                    </div>
                                    <div className="metric-card" style={{ textAlign: 'center' }}>
                                        <div className="metric-label">MACD</div>
                                        <div className="metric-value">{result.analysis.technical.macd?.value?.toFixed(2)}</div>
                                    </div>
                                    <div className="metric-card" style={{ textAlign: 'center' }}>
                                        <div className="metric-label">SMA 50</div>
                                        <div className="metric-value">{formatCurrency(result.analysis.technical.sma_50 || 0)}</div>
                                    </div>
                                    <div className="metric-card" style={{ textAlign: 'center' }}>
                                        <div className="metric-label">SMA 200</div>
                                        <div className="metric-value">{formatCurrency(result.analysis.technical.sma_200 || 0)}</div>
                                    </div>
                                </div>

                                {result.analysis.technical.signal_reasons && (
                                    <div>
                                        <div style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', marginBottom: '12px' }}>Signal Factors</div>
                                        <ul style={{ margin: 0, paddingLeft: '20px' }}>
                                            {result.analysis.technical.signal_reasons.map((reason, i) => (
                                                <li key={i} style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '8px' }}>{reason}</li>
                                            ))}
                                        </ul>
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Sentiment */}
                        {result.sentiment && (
                            <div className="card">
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                                    <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>News & Sentiment</h2>
                                    <span className={`badge ${result.sentiment.overall_label === 'Bullish' ? 'badge-success' : result.sentiment.overall_label === 'Bearish' ? 'badge-danger' : 'badge-warning'}`}>
                                        {result.sentiment.overall_label}
                                    </span>
                                </div>

                                <div style={{ marginBottom: '20px' }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '8px' }}>
                                        <span style={{ color: '#64748b' }}>Sentiment Score</span>
                                        <span style={{ color: result.sentiment.overall_sentiment >= 0 ? '#22c55e' : '#ef4444' }}>
                                            {result.sentiment.overall_sentiment.toFixed(2)}
                                        </span>
                                    </div>
                                    <div className="progress">
                                        <div
                                            className={`progress-bar ${result.sentiment.overall_sentiment >= 0 ? 'success' : 'danger'}`}
                                            style={{ width: `${Math.abs(result.sentiment.overall_sentiment) * 50 + 50}%` }}
                                        />
                                    </div>
                                </div>

                                <div style={{ fontSize: '13px', color: '#64748b', marginBottom: '12px' }}>
                                    Recent Headlines ({result.sentiment.news_count})
                                </div>
                                <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
                                    {result.sentiment.articles?.slice(0, 5).map((article, i) => (
                                        <a
                                            key={i}
                                            href={article.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            style={{
                                                display: 'block',
                                                padding: '12px',
                                                marginBottom: '8px',
                                                borderRadius: '10px',
                                                background: 'rgba(255,255,255,0.02)',
                                                textDecoration: 'none'
                                            }}
                                        >
                                            <div style={{ fontSize: '13px', color: '#e2e8f0', marginBottom: '4px' }}>{article.title}</div>
                                            <div style={{ fontSize: '13px', color: '#64748b' }}>{article.source}</div>
                                        </a>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Sidebar */}
                    <div>
                        {/* AI Recommendation */}
                        {result.analysis?.recommendation && (
                            <div className="card" style={{ marginBottom: '16px' }}>
                                <div style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', marginBottom: '12px' }}>
                                    AI Recommendation
                                </div>
                                <div style={{
                                    padding: '20px',
                                    borderRadius: '12px',
                                    background: result.analysis.recommendation.recommendation.toLowerCase().includes('buy')
                                        ? 'linear-gradient(135deg, rgba(34, 197, 94, 0.2), rgba(22, 163, 74, 0.2))'
                                        : result.analysis.recommendation.recommendation.toLowerCase().includes('sell')
                                            ? 'linear-gradient(135deg, rgba(239, 68, 68, 0.2), rgba(220, 38, 38, 0.2))'
                                            : 'linear-gradient(135deg, rgba(245, 158, 11, 0.2), rgba(217, 119, 6, 0.2))',
                                    marginBottom: '16px',
                                    textAlign: 'center'
                                }}>
                                    <div style={{ fontSize: '14px', fontWeight: 700, color: 'white' }}>
                                        {result.analysis.recommendation.recommendation}
                                    </div>
                                    <div style={{ fontSize: '13px', color: '#94a3b8' }}>
                                        Confidence: {result.analysis.recommendation.confidence}
                                    </div>
                                </div>
                                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', marginBottom: '8px' }}>
                                    <span style={{ color: '#64748b' }}>Score</span>
                                    <span style={{ color: 'white', fontWeight: 600 }}>{result.analysis.recommendation.total_score}/10</span>
                                </div>
                                <div className="progress">
                                    <div className="progress-bar primary" style={{ width: `${result.analysis.recommendation.total_score * 10}%` }} />
                                </div>
                            </div>
                        )}

                        {/* Risk Assessment */}
                        {result.analysis?.risk && (
                            <div className="card" style={{ marginBottom: '16px' }}>
                                <div style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', marginBottom: '12px' }}>
                                    Risk Assessment
                                </div>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                                    <span style={{ fontSize: '14px', fontWeight: 700, color: 'white' }}>{result.analysis.risk.risk_score}/10</span>
                                    <span className={`badge ${result.analysis.risk.risk_level === 'Low' ? 'badge-success' : result.analysis.risk.risk_level === 'High' ? 'badge-danger' : 'badge-warning'}`}>
                                        {result.analysis.risk.risk_level} Risk
                                    </span>
                                </div>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                        <span style={{ color: '#64748b' }}>Volatility</span>
                                        <span style={{ color: 'white' }}>{result.analysis.risk.annual_volatility}%</span>
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                        <span style={{ color: '#64748b' }}>Max Drawdown</span>
                                        <span style={{ color: '#ef4444' }}>-{result.analysis.risk.max_drawdown}%</span>
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                        <span style={{ color: '#64748b' }}>Sharpe Ratio</span>
                                        <span style={{ color: result.analysis.risk.sharpe_ratio > 1 ? '#22c55e' : 'white' }}>{result.analysis.risk.sharpe_ratio}</span>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Key Metrics */}
                        {result.market_data?.quote && (
                            <div className="card">
                                <div style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', marginBottom: '12px' }}>
                                    Key Metrics
                                </div>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                        <span style={{ color: '#64748b' }}>Market Cap</span>
                                        <span style={{ color: 'white' }}>{formatNumber(result.market_data.quote.market_cap)}</span>
                                    </div>
                                    {result.market_data.quote.pe_ratio && (
                                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                            <span style={{ color: '#64748b' }}>P/E Ratio</span>
                                            <span style={{ color: 'white' }}>{result.market_data.quote.pe_ratio.toFixed(2)}</span>
                                        </div>
                                    )}
                                    {result.market_data.quote.dividend_yield && (
                                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                            <span style={{ color: '#64748b' }}>Dividend Yield</span>
                                            <span style={{ color: '#22c55e' }}>{(result.market_data.quote.dividend_yield * 100).toFixed(2)}%</span>
                                        </div>
                                    )}
                                    <div className="divider"></div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                        <span style={{ color: '#64748b' }}>52W High</span>
                                        <span style={{ color: 'white' }}>{formatCurrency(result.market_data.quote.fifty_two_week_high || 0)}</span>
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px' }}>
                                        <span style={{ color: '#64748b' }}>52W Low</span>
                                        <span style={{ color: 'white' }}>{formatCurrency(result.market_data.quote.fifty_two_week_low || 0)}</span>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

export default function AnalyzePage() {
    return (
        <Suspense fallback={<div className="skeleton" style={{ height: '400px', width: '100%' }}></div>}>
            <AnalyzeContent />
        </Suspense>
    );
}
