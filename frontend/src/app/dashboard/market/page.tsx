"use client";

import React, { useState, useEffect } from 'react';

interface Competitor {
    id: string;
    name: string;
    description: string;
    threat_level: string;
    market_share: number;
    strengths: string[];
    weaknesses: string[];
    recent_moves: string[];
    pricing_position: string;
    target_segments: string[];
}

interface MarketTrend {
    id: string;
    name: string;
    description: string;
    direction: string;
    impact: string;
    relevance: number;
    timeframe: string;
    opportunities: string[];
    threats: string[];
}

interface IndustryNews {
    id: string;
    title: string;
    summary: string;
    source: string;
    published_at: string;
    sentiment: string;
    relevance_score: number;
    companies_mentioned: string[];
    topics: string[];
    url: string | null;
}

interface MarketOpportunity {
    id: string;
    title: string;
    description: string;
    segment: string;
    potential_value: number;
    probability: number;
    timeframe: string;
    requirements: string[];
    risks: string[];
    priority: string;
}

interface StrategicRecommendation {
    id: string;
    title: string;
    description: string;
    category: string;
    priority: string;
    expected_impact: string;
    investment_required: string;
    timeline: string;
    action_items: string[];
    risks: string[];
}

interface MarketIntelligence {
    generated_at: string;
    industry: string;
    market: {
        size: number;
        growth_rate: number;
        sentiment: string;
    };
    competitive_landscape: {
        our_position: string;
        our_market_share: number;
        competitors: Competitor[];
    };
    trends: MarketTrend[];
    news: IndustryNews[];
    opportunities: MarketOpportunity[];
    recommendations: StrategicRecommendation[];
    key_insights: string[];
    executive_summary: string;
}

// Icons
const Icons = {
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    globe: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="2" y1="12" x2="22" y2="12" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    users: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="9" cy="7" r="4" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M23 21v-2a4 4 0 0 0-3-3.87" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M16 3.13a4 4 0 0 1 0 7.75" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendingUp: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="17 6 23 6 23 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    target: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="12" r="6" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="12" r="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    externalLink: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="15 3 21 3 21 9" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="10" y1="14" x2="21" y2="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

export default function MarketIntelligencePage() {
    const [intelligence, setIntelligence] = useState<MarketIntelligence | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [activeTab, setActiveTab] = useState<'overview' | 'competitors' | 'trends' | 'opportunities'>('overview');
    const [selectedCompetitor, setSelectedCompetitor] = useState<Competitor | null>(null);

    const fetchIntelligence = async () => {
        setLoading(true);
        setError(null);
        try {
            const response = await fetch('/api/v1/advanced-agents/market-intelligence', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ industry: 'Financial Technology' }),
            });
            if (!response.ok) throw new Error('Failed to fetch market intelligence');
            const data = await response.json();
            setIntelligence(data);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Unknown error');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchIntelligence();
    }, []);

    const formatCurrency = (value: number) => {
        if (value >= 1000000000) return `$${(value / 1000000000).toFixed(1)}B`;
        if (value >= 1000000) return `$${(value / 1000000).toFixed(1)}M`;
        if (value >= 1000) return `$${(value / 1000).toFixed(1)}K`;
        return `$${value.toFixed(0)}`;
    };

    const formatPercent = (value: number) => `${(value * 100).toFixed(1)}%`;

    const getThreatBadge = (threat: string) => {
        switch (threat) {
            case 'high': return 'badge-danger';
            case 'medium': return 'badge-warning';
            case 'low': return 'badge-success';
            case 'emerging': return 'badge-info';
            default: return 'badge-neutral';
        }
    };

    const getDirectionIcon = (direction: string) => {
        switch (direction) {
            case 'bullish': return '📈';
            case 'bearish': return '📉';
            case 'neutral': return '➡️';
            case 'volatile': return '📊';
            default: return '•';
        }
    };

    const getSentimentColor = (sentiment: string) => {
        switch (sentiment) {
            case 'positive': return '#22c55e';
            case 'negative': return '#ef4444';
            case 'neutral': return '#94a3b8';
            case 'mixed': return '#f59e0b';
            default: return '#94a3b8';
        }
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Market Intelligence</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Competitive analysis, market trends, and strategic insights</p>
                </div>
                <button
                    onClick={fetchIntelligence}
                    disabled={loading}
                    className="btn btn-secondary"
                >
                    {loading ? <span className="animate-spin">{Icons.refresh}</span> : Icons.refresh}
                    Refresh
                </button>
            </div>

            {error && (
                <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', padding: '16px', borderRadius: '12px', marginBottom: '24px', color: '#ef4444' }}>
                    {error}
                </div>
            )}

            {/* Tabs */}
            <div style={{ display: 'flex', gap: '4px', marginBottom: '32px', background: 'rgba(255, 255, 255, 0.03)', padding: '4px', borderRadius: '12px', width: 'fit-content' }}>
                {[
                    { id: 'overview', label: 'Overview', icon: Icons.globe },
                    { id: 'competitors', label: 'Competitors', icon: Icons.users },
                    { id: 'trends', label: 'Trends', icon: Icons.trendingUp },
                    { id: 'opportunities', label: 'Opportunities', icon: Icons.target }
                ].map((tab) => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id as any)}
                        className={`btn btn-sm ${activeTab === tab.id ? 'btn-secondary' : 'btn-ghost'}`}
                        style={{
                            background: activeTab === tab.id ? 'rgba(255, 255, 255, 0.1)' : 'transparent',
                            color: activeTab === tab.id ? 'white' : '#94a3b8',
                            gap: '8px'
                        }}
                    >
                        {tab.icon} {tab.label}
                    </button>
                ))}
            </div>

            {loading && !intelligence ? (
                <div className="card" style={{ padding: '64px', textAlign: 'center', color: '#64748b' }}>
                    <div className="animate-spin" style={{ width: '32px', height: '32px', border: '3px solid rgba(255,255,255,0.1)', borderTopColor: '#38bdf8', borderRadius: '50%', margin: '0 auto 16px' }}></div>
                    Gathering market intelligence...
                </div>
            ) : intelligence ? (
                <>
                    {/* Overview Tab */}
                    {activeTab === 'overview' && (
                        <div className="animate-fade-in">
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                                <div className="metric-card">
                                    <div className="metric-label">Market Size</div>
                                    <div className="metric-value">{formatCurrency(intelligence.market.size)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Growth Rate</div>
                                    <div className="metric-value" style={{ color: '#22c55e' }}>{formatPercent(intelligence.market.growth_rate)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Our Position</div>
                                    <div className="metric-value" style={{ color: 'white' }}>
                                        {intelligence.competitive_landscape.our_position.charAt(0).toUpperCase() + intelligence.competitive_landscape.our_position.slice(1)}
                                    </div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Our Market Share</div>
                                    <div className="metric-value" style={{ color: '#38bdf8' }}>{intelligence.competitive_landscape.our_market_share.toFixed(1)}%</div>
                                </div>
                            </div>

                            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                                {/* Executive Summary */}
                                <div className="col-span-1 lg:col-span-8">
                                    <div className="card">
                                        <h3 className="section-title" style={{ marginBottom: '16px' }}>Executive Summary</h3>
                                        <p style={{ color: '#cbd5e1', lineHeight: '1.6' }}>{intelligence.executive_summary}</p>
                                    </div>
                                </div>

                                {/* Key Insights */}
                                <div className="col-span-1 lg:col-span-4">
                                    <div className="card" style={{ height: '100%' }}>
                                        <h3 className="section-title" style={{ marginBottom: '16px' }}>Key Insights</h3>
                                        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                            {intelligence.key_insights.map((insight, idx) => (
                                                <div key={idx} style={{ display: 'flex', gap: '12px', fontSize: '13px' }}>
                                                    <span style={{ color: '#38bdf8' }}>•</span>
                                                    <span style={{ color: '#cbd5e1' }}>{insight.slice(2).trim()}</span>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Recent News */}
                            {intelligence.news.length > 0 && (
                                <div className="card" style={{ marginTop: '24px' }}>
                                    <h3 className="section-title" style={{ marginBottom: '16px' }}>Industry News</h3>
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '16px' }}>
                                        {intelligence.news.slice(0, 6).map((news) => (
                                            <div key={news.id} className="card card-hover" style={{ background: 'rgba(255,255,255,0.03)', padding: '16px' }}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>{news.source} • {new Date(news.published_at).toLocaleDateString()}</div>
                                                    <div style={{ fontSize: '11px', fontWeight: 600, color: getSentimentColor(news.sentiment) }}>{news.sentiment.toUpperCase()}</div>
                                                </div>
                                                <h4 style={{ fontSize: '14px', fontWeight: 600, color: 'white', marginBottom: '8px', lineHeight: '1.4' }}>{news.title}</h4>
                                                <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: '1.5', marginBottom: '12px' }}>{news.summary}</p>
                                                {news.url && (
                                                    <a href={news.url} target="_blank" rel="noopener noreferrer" style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '12px', color: '#38bdf8', textDecoration: 'none' }}>
                                                        Read More {Icons.externalLink}
                                                    </a>
                                                )}
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Competitors Tab */}
                    {activeTab === 'competitors' && (
                        <div className="animate-fade-in">
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '16px' }}>
                                {intelligence.competitive_landscape.competitors.map((competitor) => (
                                    <div
                                        key={competitor.id}
                                        onClick={() => setSelectedCompetitor(competitor)}
                                        className="card card-hover"
                                        style={{ cursor: 'pointer' }}
                                    >
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                                            <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white' }}>{competitor.name}</h3>
                                            <span className={`badge ${getThreatBadge(competitor.threat_level)}`}>
                                                {competitor.threat_level} threat
                                            </span>
                                        </div>
                                        <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px', lineHeight: '1.5' }}>{competitor.description}</p>

                                        <div style={{ marginBottom: '16px' }}>
                                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '12px' }}>
                                                <span style={{ color: '#94a3b8' }}>Market Share</span>
                                                <span style={{ color: 'white', fontWeight: 600 }}>{competitor.market_share.toFixed(1)}%</span>
                                            </div>
                                            <div style={{ height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                                                <div style={{ height: '100%', width: `${competitor.market_share}%`, background: '#38bdf8', borderRadius: '3px' }}></div>
                                            </div>
                                        </div>

                                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                                            {competitor.target_segments.slice(0, 3).map((seg, i) => (
                                                <span key={i} className="badge badge-neutral" style={{ fontSize: '10px' }}>{seg.replace(/_/g, ' ')}</span>
                                            ))}
                                        </div>
                                    </div>
                                ))}
                            </div>

                            {/* Competitor Detail Modal */}
                            {selectedCompetitor && (
                                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                                    <div className="card" style={{ maxWidth: '700px', width: '100%', maxHeight: '90vh', overflowY: 'auto' }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                                            <div>
                                                <h3 style={{ fontSize: '20px', fontWeight: 700, color: 'white', margin: 0 }}>{selectedCompetitor.name}</h3>
                                            </div>
                                            <button onClick={() => setSelectedCompetitor(null)} className="btn btn-ghost" style={{ padding: '8px' }}>✕</button>
                                        </div>

                                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px', marginBottom: '24px' }}>
                                            <div className="metric-card">
                                                <div className="metric-label">Market Share</div>
                                                <div className="metric-value" style={{ color: '#38bdf8' }}>{selectedCompetitor.market_share.toFixed(1)}%</div>
                                            </div>
                                            <div className="metric-card">
                                                <div className="metric-label">Pricing</div>
                                                <div className="metric-value" style={{ color: 'white', textTransform: 'capitalize' }}>{selectedCompetitor.pricing_position}</div>
                                            </div>
                                        </div>

                                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '24px' }}>
                                            <div>
                                                <h4 style={{ fontSize: '13px', color: '#22c55e', fontWeight: 700, textTransform: 'uppercase', marginBottom: '12px' }}>Strengths</h4>
                                                <ul style={{ padding: 0, margin: 0, listStyle: 'none' }}>
                                                    {selectedCompetitor.strengths.map((s, i) => (
                                                        <li key={i} style={{ display: 'flex', gap: '8px', fontSize: '13px', color: '#cbd5e1', marginBottom: '8px' }}>
                                                            <span style={{ color: '#22c55e' }}>✓</span> {s}
                                                        </li>
                                                    ))}
                                                </ul>
                                            </div>
                                            <div>
                                                <h4 style={{ fontSize: '13px', color: '#ef4444', fontWeight: 700, textTransform: 'uppercase', marginBottom: '12px' }}>Weaknesses</h4>
                                                <ul style={{ padding: 0, margin: 0, listStyle: 'none' }}>
                                                    {selectedCompetitor.weaknesses.map((w, i) => (
                                                        <li key={i} style={{ display: 'flex', gap: '8px', fontSize: '13px', color: '#cbd5e1', marginBottom: '8px' }}>
                                                            <span style={{ color: '#ef4444' }}>✗</span> {w}
                                                        </li>
                                                    ))}
                                                </ul>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Trends Tab */}
                    {activeTab === 'trends' && (
                        <div className="animate-fade-in">
                            <div style={{ display: 'grid', gap: '16px' }}>
                                {intelligence.trends.map((trend) => (
                                    <div key={trend.id} className="card">
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                                <span style={{ fontSize: '24px' }}>{getDirectionIcon(trend.direction)}</span>
                                                <div>
                                                    <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white' }}>{trend.name}</h3>
                                                    <div style={{ fontSize: '13px', color: '#94a3b8' }}>{trend.timeframe.replace(/_/g, ' ')}</div>
                                                </div>
                                            </div>
                                            <span className={`badge ${trend.impact === 'high' ? 'badge-danger' : trend.impact === 'medium' ? 'badge-warning' : 'badge-success'}`}>
                                                {trend.impact} impact
                                            </span>
                                        </div>

                                        <p style={{ color: '#cbd5e1', lineHeight: '1.6', fontSize: '14px', marginBottom: '16px' }}>{trend.description}</p>

                                        <div style={{ marginBottom: '16px' }}>
                                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '12px' }}>
                                                <span style={{ color: '#94a3b8' }}>Relevance Score</span>
                                                <span style={{ color: 'white', fontWeight: 600 }}>{(trend.relevance * 100).toFixed(0)}%</span>
                                            </div>
                                            <div style={{ height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                                                <div style={{ height: '100%', width: `${trend.relevance * 100}%`, background: '#38bdf8', borderRadius: '3px' }}></div>
                                            </div>
                                        </div>

                                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '24px' }}>
                                            <div style={{ background: 'rgba(34, 197, 94, 0.1)', padding: '12px', borderRadius: '8px' }}>
                                                <h4 style={{ fontSize: '12px', color: '#22c55e', fontWeight: 700, marginBottom: '8px' }}>Opportunities</h4>
                                                <ul style={{ padding: 0, margin: 0, listStyle: 'none' }}>
                                                    {trend.opportunities.map((opp, i) => (
                                                        <li key={i} style={{ display: 'flex', gap: '8px', fontSize: '13px', color: '#cbd5e1', marginBottom: '4px' }}>• {opp}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                            <div style={{ background: 'rgba(239, 68, 68, 0.1)', padding: '12px', borderRadius: '8px' }}>
                                                <h4 style={{ fontSize: '12px', color: '#ef4444', fontWeight: 700, marginBottom: '8px' }}>Threats</h4>
                                                <ul style={{ padding: 0, margin: 0, listStyle: 'none' }}>
                                                    {trend.threats.map((threat, i) => (
                                                        <li key={i} style={{ display: 'flex', gap: '8px', fontSize: '13px', color: '#cbd5e1', marginBottom: '4px' }}>• {threat}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Opportunities Tab */}
                    {activeTab === 'opportunities' && (
                        <div className="animate-fade-in">
                            <div style={{ display: 'grid', gap: '16px' }}>
                                {intelligence.opportunities.map((opp) => (
                                    <div key={opp.id} className="card">
                                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px' }}>
                                            <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white' }}>{opp.title}</h3>
                                            <span className={`badge ${opp.priority === 'high' ? 'badge-success' : opp.priority === 'medium' ? 'badge-warning' : 'badge-info'}`}>
                                                {opp.priority} priority
                                            </span>
                                        </div>
                                        <p style={{ color: '#cbd5e1', fontSize: '14px', marginBottom: '16px' }}>{opp.description}</p>

                                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '16px' }}>
                                            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                                                <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>Potential Value</div>
                                                <div style={{ fontSize: '14px', fontWeight: 700, color: '#38bdf8' }}>{formatCurrency(opp.potential_value)}</div>
                                            </div>
                                            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                                                <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>Probability</div>
                                                <div style={{ fontSize: '14px', fontWeight: 700, color: '#22c55e' }}>{(opp.probability * 100).toFixed(0)}%</div>
                                            </div>
                                            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                                                <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>Segment</div>
                                                <div style={{ fontSize: '14px', fontWeight: 700, color: 'white', textTransform: 'capitalize' }}>{opp.segment.replace(/_/g, ' ')}</div>
                                            </div>
                                            <div style={{ background: 'rgba(255,255,255,0.03)', padding: '12px', borderRadius: '8px' }}>
                                                <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '4px' }}>Timeframe</div>
                                                <div style={{ fontSize: '14px', fontWeight: 700, color: 'white' }}>{opp.timeframe}</div>
                                            </div>
                                        </div>

                                        <div style={{ display: 'flex', gap: '24px' }}>
                                            <div style={{ flex: 1 }}>
                                                <h4 style={{ fontSize: '12px', color: '#64748b', fontWeight: 700, textTransform: 'uppercase', marginBottom: '8px' }}>Requirements</h4>
                                                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                                                    {opp.requirements.map((req, i) => (
                                                        <span key={i} className="badge badge-neutral" style={{ color: '#38bdf8' }}>{req}</span>
                                                    ))}
                                                </div>
                                            </div>
                                            <div style={{ flex: 1 }}>
                                                <h4 style={{ fontSize: '12px', color: '#64748b', fontWeight: 700, textTransform: 'uppercase', marginBottom: '8px' }}>Risks</h4>
                                                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                                                    {opp.risks.map((risk, i) => (
                                                        <span key={i} className="badge badge-neutral" style={{ color: '#ef4444' }}>{risk}</span>
                                                    ))}
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </>
            ) : null}
        </div>
    );
}
