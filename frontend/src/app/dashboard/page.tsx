'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { marketData, query, type StockQuote, type QueryResult } from '@/lib/api';
import { formatCurrency, formatPercent, formatNumber } from '@/lib/utils';

// SVG Icons
const Icons = {
    chart: (
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M18 20V10M12 20V4M6 20v-6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    star: (
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    file: (
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    bell: (
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M18 8A6 6 0 006 8c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 01-3.46 0" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    plus: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 5v14M5 12h14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0114.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0020.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendUp: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 6l-9.5 9.5-5-5L1 18" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M17 6h6v6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    arrowRight: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M5 12h14M12 5l7 7-7 7" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    search: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="11" cy="11" r="8" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M21 21l-4.35-4.35" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 6v6l4 2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

const POPULAR_TICKERS = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA'];

export default function DashboardPage() {
    const [quotes, setQuotes] = useState<StockQuote[]>([]);
    const [recentQueries, setRecentQueries] = useState<QueryResult[]>([]);
    const [loading, setLoading] = useState(true);
    const [searchTicker, setSearchTicker] = useState('');

    useEffect(() => {
        loadDashboardData();
    }, []);

    const loadDashboardData = async () => {
        setLoading(true);
        try {
            const quotePromises = POPULAR_TICKERS.map(ticker =>
                marketData.quote(ticker).catch(() => null)
            );
            const results = await Promise.all(quotePromises);
            setQuotes(results.filter(Boolean) as StockQuote[]);

            try {
                const history = await query.history(5);
                setRecentQueries(history);
            } catch { }
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleQuickSearch = (e: React.FormEvent) => {
        e.preventDefault();
        if (searchTicker.trim()) {
            window.location.href = `/dashboard/analyze?ticker=${searchTicker.trim().toUpperCase()}`;
        }
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ marginBottom: '32px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
                    <div>
                        <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Dashboard</h1>
                        <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Welcome back! Here's your financial overview.</p>
                    </div>
                    <Link href="/dashboard/analyze" className="btn btn-primary">
                        {Icons.plus}
                        New Analysis
                    </Link>
                </div>
            </div>

            {/* Quick Analysis */}
            <div className="card" style={{ marginBottom: '32px' }}>
                <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: '0 0 8px 0' }}>Quick Analysis</h2>
                <p style={{ fontSize: '13px', color: '#64748b', margin: '0 0 20px 0' }}>Enter a stock ticker to get instant AI-powered insights</p>

                <form onSubmit={handleQuickSearch} style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
                    <input
                        type="text"
                        value={searchTicker}
                        onChange={(e) => setSearchTicker(e.target.value.toUpperCase())}
                        placeholder="Enter stock ticker (e.g., AAPL)"
                        className="input"
                        style={{ flex: 1, maxWidth: '400px' }}
                    />
                    <button type="submit" className="btn btn-primary">
                        {Icons.search}
                        Analyze
                    </button>
                </form>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                    <span style={{ fontSize: '13px', color: '#64748b' }}>Popular:</span>
                    {POPULAR_TICKERS.map(ticker => (
                        <Link
                            key={ticker}
                            href={`/dashboard/analyze?ticker=${ticker}`}
                            style={{
                                padding: '6px 12px',
                                borderRadius: '8px',
                                background: 'rgba(255,255,255,0.04)',
                                border: '1px solid rgba(255,255,255,0.06)',
                                color: '#e2e8f0',
                                fontSize: '13px',
                                fontWeight: 500,
                                textDecoration: 'none'
                            }}
                        >
                            {ticker}
                        </Link>
                    ))}
                </div>
            </div>

            {/* Stats Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                {[
                    { icon: Icons.chart, label: 'Analyses Today', value: recentQueries.length.toString(), color: '#38bdf8' },
                    { icon: Icons.star, label: 'Watchlists', value: '3', color: '#22c55e' },
                    { icon: Icons.file, label: 'Reports', value: '12', color: '#38bdf8' },
                    { icon: Icons.bell, label: 'Alerts', value: '5', color: '#f59e0b' },
                ].map((stat, i) => (
                    <div key={i} className="stat-card" style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                        <div style={{
                            width: '48px',
                            height: '48px',
                            borderRadius: '12px',
                            background: `${stat.color}20`,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: stat.color
                        }}>
                            {stat.icon}
                        </div>
                        <div>
                            <div style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.04em' }}>{stat.label}</div>
                            <div style={{ fontSize: '13px', fontWeight: 700, color: 'white' }}>{stat.value}</div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Market Overview */}
            <div style={{ marginBottom: '32px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                    <div>
                        <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>Market Overview</h2>
                        <p style={{ fontSize: '13px', color: '#64748b', marginTop: '4px' }}>Track popular stocks in real-time</p>
                    </div>
                    <button onClick={loadDashboardData} className="btn btn-ghost btn-sm" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        {Icons.refresh}
                        Refresh
                    </button>
                </div>

                {loading ? (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
                        {[1, 2, 3, 4, 5, 6].map(i => (
                            <div key={i} className="card">
                                <div className="skeleton" style={{ height: '24px', width: '80px', marginBottom: '12px' }}></div>
                                <div className="skeleton" style={{ height: '32px', width: '120px', marginBottom: '12px' }}></div>
                                <div className="skeleton" style={{ height: '16px', width: '60px' }}></div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
                        {quotes.map((quote) => {
                            const changePercent = quote.previous_close
                                ? ((quote.price - quote.previous_close) / quote.previous_close) * 100
                                : 0;
                            const isPositive = changePercent >= 0;

                            return (
                                <Link
                                    key={quote.ticker}
                                    href={`/dashboard/analyze?ticker=${quote.ticker}`}
                                    className="card card-hover"
                                    style={{ textDecoration: 'none' }}
                                >
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                                        <div>
                                            <div style={{ fontSize: '13px', fontWeight: 700, color: 'white' }}>{quote.ticker}</div>
                                            <div style={{ fontSize: '13px', color: '#64748b', maxWidth: '140px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{quote.name}</div>
                                        </div>
                                        <span className={isPositive ? 'badge badge-success' : 'badge badge-danger'}>
                                            {isPositive ? '↑' : '↓'} {Math.abs(changePercent).toFixed(2)}%
                                        </span>
                                    </div>

                                    <div style={{ fontSize: '13px', fontWeight: 700, color: 'white', marginBottom: '16px' }}>
                                        {formatCurrency(quote.price)}
                                    </div>

                                    <div style={{ display: 'flex', gap: '24px', paddingTop: '12px', borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                                        <div>
                                            <div style={{ fontSize: '13px', color: '#64748b', textTransform: 'uppercase' }}>Volume</div>
                                            <div style={{ fontSize: '13px', color: '#e2e8f0', fontWeight: 500 }}>{formatNumber(quote.volume)}</div>
                                        </div>
                                        {quote.market_cap && (
                                            <div>
                                                <div style={{ fontSize: '13px', color: '#64748b', textTransform: 'uppercase' }}>Mkt Cap</div>
                                                <div style={{ fontSize: '13px', color: '#e2e8f0', fontWeight: 500 }}>{formatNumber(quote.market_cap)}</div>
                                            </div>
                                        )}
                                    </div>
                                </Link>
                            );
                        })}
                    </div>
                )}
            </div>

            {/* Two Column Layout */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '24px' }}>
                {/* Recent Analyses */}
                <div className="card" style={{ padding: 0 }}>
                    <div style={{ padding: '20px 24px', borderBottom: '1px solid rgba(255,255,255,0.06)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>Recent Analyses</h2>
                        <Link href="/dashboard/history" style={{ fontSize: '13px', color: '#38bdf8', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '4px' }}>
                            View all {Icons.arrowRight}
                        </Link>
                    </div>

                    <div style={{ padding: '12px' }}>
                        {recentQueries.length === 0 ? (
                            <div className="empty-state">
                                <div style={{ color: '#38bdf8', marginBottom: '12px' }}>{Icons.chart}</div>
                                <div style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '4px' }}>No analyses yet</div>
                                <div style={{ fontSize: '13px', color: '#64748b' }}>Start by analyzing a stock</div>
                            </div>
                        ) : (
                            recentQueries.map((q) => (
                                <Link
                                    key={q.id}
                                    href={`/dashboard/history?id=${q.id}`}
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'space-between',
                                        padding: '14px',
                                        borderRadius: '10px',
                                        marginBottom: '4px',
                                        textDecoration: 'none',
                                        background: 'rgba(255,255,255,0.02)'
                                    }}
                                >
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                        <div style={{
                                            width: '40px',
                                            height: '40px',
                                            borderRadius: '10px',
                                            background: 'rgba(56, 189, 248, 0.15)',
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            fontSize: '13px',
                                            fontWeight: 600,
                                            color: '#7dd3fc'
                                        }}>
                                            {q.ticker?.slice(0, 2) || 'Q'}
                                        </div>
                                        <div>
                                            <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>{q.ticker || 'Analysis'}</div>
                                            <div style={{ fontSize: '13px', color: '#64748b', maxWidth: '160px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                                {q.summary?.slice(0, 30)}...
                                            </div>
                                        </div>
                                    </div>
                                    <span className={q.status === 'completed' ? 'badge badge-success' : 'badge badge-warning'}>
                                        {q.status}
                                    </span>
                                </Link>
                            ))
                        )}
                    </div>
                </div>

                {/* Top Movers */}
                <div className="card" style={{ padding: 0 }}>
                    <div style={{ padding: '20px 24px', borderBottom: '1px solid rgba(255,255,255,0.06)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>Top Movers</h2>
                        <span className="badge badge-neutral">Today</span>
                    </div>

                    <div style={{ padding: '12px' }}>
                        {quotes
                            .map(q => ({
                                ...q,
                                change: q.previous_close ? ((q.price - q.previous_close) / q.previous_close) * 100 : 0
                            }))
                            .sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
                            .slice(0, 5)
                            .map((quote) => {
                                const isPositive = quote.change >= 0;

                                return (
                                    <div key={quote.ticker} style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'space-between',
                                        padding: '14px',
                                        borderRadius: '10px',
                                        marginBottom: '4px',
                                        background: 'rgba(255,255,255,0.02)'
                                    }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                            <div style={{
                                                width: '40px',
                                                height: '40px',
                                                borderRadius: '10px',
                                                background: isPositive ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                                                display: 'flex',
                                                alignItems: 'center',
                                                justifyContent: 'center',
                                                color: isPositive ? '#22c55e' : '#ef4444'
                                            }}>
                                                {Icons.trendUp}
                                            </div>
                                            <div>
                                                <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>{quote.ticker}</div>
                                                <div style={{ fontSize: '13px', color: '#64748b' }}>{formatCurrency(quote.price)}</div>
                                            </div>
                                        </div>
                                        <div style={{ fontSize: '13px', fontWeight: 600, color: isPositive ? '#22c55e' : '#ef4444' }}>
                                            {formatPercent(quote.change)}
                                        </div>
                                    </div>
                                );
                            })}
                    </div>
                </div>
            </div>
        </div>
    );
}
