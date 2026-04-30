"use client";

import React, { useState, useEffect } from 'react';

interface SalesRep {
    id: string;
    name: string;
    team: string;
    quota: number;
    closed_revenue: number;
    pipeline_value: number;
    deals_closed: number;
    deals_lost: number;
    avg_deal_size: number;
    avg_sales_cycle_days: number;
    win_rate: number;
    activities_count: number;
    performance_tier: string;
    quota_attainment: number;
}

interface Deal {
    id: string;
    name: string;
    amount: number;
    stage: string;
    rep_id: string;
    customer_id: string;
    created_at: string;
    expected_close_date: string | null;
    probability: number;
    days_in_stage: number;
    health: string;
    risk_factors: string[];
}

interface PipelineData {
    total_value: number;
    weighted_value: number;
    deal_count: number;
    avg_deal_size: number;
    by_stage: Record<string, { count: number; value: number; avg_days: number }>;
    healthy_deals: number;
    at_risk_deals: number;
    stalled_deals: number;
    coverage_ratio: number;
    expected_close_this_month: number;
}

interface CoachingRecommendation {
    rep_id: string;
    rep_name: string;
    priority: string;
    focus_area: string;
    recommendation: string;
    expected_impact: string;
    action_items: string[];
}

interface SalesPerformance {
    generated_at: string;
    period: string;
    pipeline: PipelineData;
    team: {
        quota: number;
        attainment: number;
        closed_revenue: number;
    };
    reps: SalesRep[];
    top_performers: string[];
    needs_coaching: string[];
    at_risk_deals: Deal[];
    top_deals: Deal[];
    insights: Array<{
        id: string;
        category: string;
        title: string;
        description: string;
        severity: string;
    }>;
    coaching_recommendations: CoachingRecommendation[];
    forecast: {
        current_month: number;
        current_quarter: number;
        confidence: number;
    };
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
    trendingUp: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="17 6 23 6 23 12" strokeLinecap="round" strokeLinejoin="round" />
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
    barChart: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="20" x2="18" y2="10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="20" x2="12" y2="4" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="6" y1="20" x2="6" y2="14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    bookOpen: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    award: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="8" r="7" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alertCircle: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="8" x2="12" y2="12" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="16" x2="12.01" y2="16" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

export default function SalesPerformancePage() {
    const [performance, setPerformance] = useState<SalesPerformance | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [activeTab, setActiveTab] = useState<'overview' | 'reps' | 'pipeline' | 'coaching'>('overview');
    const [selectedRep, setSelectedRep] = useState<SalesRep | null>(null);

    const fetchPerformance = async () => {
        setLoading(true);
        setError(null);
        try {
            const response = await fetch('/api/v1/advanced-agents/sales-performance', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ period: 'monthly' }),
            });
            if (!response.ok) throw new Error('Failed to fetch sales performance');
            const data = await response.json();
            setPerformance(data);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Unknown error');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchPerformance();
    }, []);

    const formatCurrency = (value: number) => {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0,
        }).format(value);
    };

    const formatPercent = (value: number) => `${value.toFixed(1)}%`;

    const getTierBadge = (tier: string) => {
        switch (tier) {
            case 'top_performer': return 'badge-success';
            case 'above_average': return 'badge-info';
            case 'average': return 'badge-neutral';
            case 'below_average': return 'badge-warning';
            case 'underperforming': return 'badge-danger';
            default: return 'badge-neutral';
        }
    };

    const getHealthBadge = (health: string) => {
        switch (health) {
            case 'healthy': return 'badge-success';
            case 'at_risk': return 'badge-warning';
            case 'stalled': return 'badge-danger'; // Stalled is bad, red
            case 'slipping': return 'badge-danger';
            default: return 'badge-neutral';
        }
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Sales Performance</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Pipeline analysis, rep tracking, and coaching insights</p>
                </div>
                <button
                    onClick={fetchPerformance}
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
                    { id: 'overview', label: 'Overview', icon: Icons.trendingUp },
                    { id: 'reps', label: 'Representatives', icon: Icons.users },
                    { id: 'pipeline', label: 'Pipeline', icon: Icons.barChart },
                    { id: 'coaching', label: 'Coaching', icon: Icons.bookOpen }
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

            {loading && !performance ? (
                <div className="card" style={{ padding: '64px', textAlign: 'center', color: '#64748b' }}>
                    <div className="animate-spin" style={{ width: '32px', height: '32px', border: '3px solid rgba(255,255,255,0.1)', borderTopColor: '#38bdf8', borderRadius: '50%', margin: '0 auto 16px' }}></div>
                    Analyzing sales performance...
                </div>
            ) : performance ? (
                <>
                    {/* Overview Tab */}
                    {activeTab === 'overview' && (
                        <div className="animate-fade-in">
                            {/* Team Summary Cards */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                                <div className="metric-card">
                                    <div className="metric-label">Closed Revenue</div>
                                    <div className="metric-value">{formatCurrency(performance.team.closed_revenue)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Quota Attainment</div>
                                    <div className="metric-value" style={{ color: performance.team.attainment >= 80 ? '#22c55e' : performance.team.attainment >= 50 ? '#f59e0b' : '#ef4444' }}>
                                        {formatPercent(performance.team.attainment)}
                                    </div>
                                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Target: {formatCurrency(performance.team.quota)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Pipeline Value</div>
                                    <div className="metric-value" style={{ color: '#38bdf8' }}>{formatCurrency(performance.pipeline.total_value)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Forecast (Quarter)</div>
                                    <div className="metric-value">{formatCurrency(performance.forecast.current_quarter)}</div>
                                </div>
                            </div>

                            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                                {/* Top Performers & Needs Coaching */}
                                <div className="col-span-1 lg:col-span-6">
                                    <div className="card" style={{ height: '100%' }}>
                                        <h3 className="section-title" style={{ marginBottom: '16px' }}>{Icons.award} Top Performers</h3>
                                        {performance.top_performers?.length > 0 ? (
                                            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                                {performance.top_performers.map((name, idx) => (
                                                    <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px', background: 'rgba(34, 197, 94, 0.1)', border: '1px solid rgba(34, 197, 94, 0.2)', borderRadius: '8px' }}>
                                                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                                            <span style={{ fontSize: '16px' }}>{idx === 0 ? '🥇' : idx === 1 ? '🥈' : '🥉'}</span>
                                                            <span style={{ fontWeight: 600, color: 'white' }}>{name}</span>
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        ) : (
                                            <p style={{ color: '#64748b' }}>No top performers yet</p>
                                        )}
                                    </div>
                                </div>

                                <div className="col-span-1 lg:col-span-6">
                                    <div className="card" style={{ height: '100%' }}>
                                        <h3 className="section-title" style={{ marginBottom: '16px' }}>{Icons.bookOpen} Needs Coaching</h3>
                                        {performance.needs_coaching?.length > 0 ? (
                                            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                                {performance.needs_coaching.map((name, idx) => (
                                                    <div key={idx} style={{ display: 'flex', alignItems: 'center', padding: '12px', background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.2)', borderRadius: '8px' }}>
                                                        <span style={{ marginRight: '12px' }}>⚠️</span>
                                                        <span style={{ fontWeight: 600, color: '#facc15' }}>{name}</span>
                                                    </div>
                                                ))}
                                            </div>
                                        ) : (
                                            <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8' }}>All reps performing well</div>
                                        )}
                                    </div>
                                </div>
                            </div>

                            {/* Insights */}
                            {performance.insights?.length > 0 && (
                                <div className="card" style={{ marginTop: '24px' }}>
                                    <h3 className="section-title" style={{ marginBottom: '16px' }}>Performance Insights</h3>
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '16px' }}>
                                        {performance.insights.map((insight) => (
                                            <div key={insight.id} className="card card-hover" style={{ background: 'rgba(255,255,255,0.03)', padding: '16px' }}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                                    <span style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{insight.title}</span>
                                                    <span className={`badge ${insight.severity === 'positive' ? 'badge-success' : insight.severity === 'critical' ? 'badge-danger' : 'badge-warning'}`} style={{ fontSize: '10px' }}>
                                                        {insight.severity}
                                                    </span>
                                                </div>
                                                <p style={{ fontSize: '12px', color: '#94a3b8', margin: 0 }}>{insight.description}</p>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Reps Tab */}
                    {activeTab === 'reps' && (
                        <div className="animate-fade-in">
                            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                                <div style={{ overflowX: 'auto' }}>
                                    <table className="data-table">
                                        <thead>
                                            <tr>
                                                <th>Rep</th>
                                                <th>Team</th>
                                                <th style={{ textAlign: 'right' }}>Quota</th>
                                                <th style={{ textAlign: 'right' }}>Closed</th>
                                                <th style={{ textAlign: 'right' }}>Attainment</th>
                                                <th style={{ textAlign: 'right' }}>Pipeline</th>
                                                <th style={{ textAlign: 'right' }}>Win Rate</th>
                                                <th style={{ textAlign: 'center' }}>Status</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {performance.reps?.map((rep) => (
                                                <tr
                                                    key={rep.id}
                                                    onClick={() => setSelectedRep(rep)}
                                                    style={{ cursor: 'pointer' }}
                                                >
                                                    <td style={{ fontWeight: 500, color: 'white' }}>{rep.name}</td>
                                                    <td style={{ color: '#94a3b8' }}>{rep.team}</td>
                                                    <td style={{ textAlign: 'right', color: '#94a3b8' }}>{formatCurrency(rep.quota)}</td>
                                                    <td style={{ textAlign: 'right', color: '#22c55e' }}>{formatCurrency(rep.closed_revenue)}</td>
                                                    <td style={{ textAlign: 'right' }}>
                                                        <span style={{ color: rep.quota_attainment >= 80 ? '#22c55e' : rep.quota_attainment >= 50 ? '#f59e0b' : '#ef4444' }}>
                                                            {formatPercent(rep.quota_attainment)}
                                                        </span>
                                                    </td>
                                                    <td style={{ textAlign: 'right', color: '#38bdf8' }}>{formatCurrency(rep.pipeline_value)}</td>
                                                    <td style={{ textAlign: 'right', color: '#94a3b8' }}>{formatPercent(rep.win_rate)}</td>
                                                    <td style={{ textAlign: 'center' }}>
                                                        <span className={`badge ${getTierBadge(rep.performance_tier)}`}>
                                                            {rep.performance_tier.replace(/_/g, ' ')}
                                                        </span>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            {/* Rep Detail Modal */}
                            {selectedRep && (
                                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                                    <div className="card" style={{ maxWidth: '600px', width: '100%' }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                                            <div>
                                                <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', margin: 0 }}>{selectedRep.name}</h3>
                                                <div style={{ color: '#94a3b8', fontSize: '13px' }}>{selectedRep.team}</div>
                                            </div>
                                            <button onClick={() => setSelectedRep(null)} className="btn btn-ghost" style={{ padding: '8px' }}>✕</button>
                                        </div>

                                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
                                            <div className="metric-card">
                                                <div className="metric-label">Deals Closed</div>
                                                <div className="metric-value">{selectedRep.deals_closed}</div>
                                            </div>
                                            <div className="metric-card">
                                                <div className="metric-label">Deals Lost</div>
                                                <div className="metric-value" style={{ color: '#ef4444' }}>{selectedRep.deals_lost}</div>
                                            </div>
                                            <div className="metric-card">
                                                <div className="metric-label">Avg Deal Size</div>
                                                <div className="metric-value">{formatCurrency(selectedRep.avg_deal_size)}</div>
                                            </div>
                                            <div className="metric-card">
                                                <div className="metric-label">Avg Sales Cycle</div>
                                                <div className="metric-value">{selectedRep.avg_sales_cycle_days.toFixed(0)} days</div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Pipeline Tab */}
                    {activeTab === 'pipeline' && (
                        <div className="animate-fade-in">
                            {/* Pipeline Summary */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                                <div className="metric-card">
                                    <div className="metric-label">Total Pipeline</div>
                                    <div className="metric-value">{formatCurrency(performance.pipeline.total_value)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Weighted Value</div>
                                    <div className="metric-value" style={{ color: '#38bdf8' }}>{formatCurrency(performance.pipeline.weighted_value)}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Coverage Ratio</div>
                                    <div className="metric-value" style={{ color: performance.pipeline.coverage_ratio >= 3 ? '#22c55e' : performance.pipeline.coverage_ratio >= 2 ? '#f59e0b' : '#ef4444' }}>
                                        {performance.pipeline.coverage_ratio.toFixed(1)}x
                                    </div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label">Avg Deal Size</div>
                                    <div className="metric-value">{formatCurrency(performance.pipeline.avg_deal_size)}</div>
                                </div>
                            </div>

                            {/* Deal Health */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '24px' }}>
                                <div className="card" style={{ padding: '16px', background: 'rgba(34, 197, 94, 0.1)', border: '1px solid rgba(34, 197, 94, 0.2)', textAlign: 'center' }}>
                                    <div style={{ color: '#22c55e', fontSize: '13px', fontWeight: 600 }}>Healthy Deals</div>
                                    <div style={{ fontSize: '24px', fontWeight: 700, color: 'white' }}>{performance.pipeline.healthy_deals}</div>
                                </div>
                                <div className="card" style={{ padding: '16px', background: 'rgba(234, 179, 8, 0.1)', border: '1px solid rgba(234, 179, 8, 0.2)', textAlign: 'center' }}>
                                    <div style={{ color: '#facc15', fontSize: '13px', fontWeight: 600 }}>At Risk Deals</div>
                                    <div style={{ fontSize: '24px', fontWeight: 700, color: 'white' }}>{performance.pipeline.at_risk_deals}</div>
                                </div>
                                <div className="card" style={{ padding: '16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', textAlign: 'center' }}>
                                    <div style={{ color: '#ef4444', fontSize: '13px', fontWeight: 600 }}>Stalled Deals</div>
                                    <div style={{ fontSize: '24px', fontWeight: 700, color: 'white' }}>{performance.pipeline.stalled_deals}</div>
                                </div>
                            </div>

                            {/* At Risk Deals Table */}
                            {performance.at_risk_deals?.length > 0 && (
                                <div className="card">
                                    <h3 className="section-title" style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                        {Icons.alertCircle} Deals Requiring Attention
                                    </h3>
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        {performance.at_risk_deals.map((deal) => (
                                            <div key={deal.id} className="card card-hover" style={{ background: 'rgba(255,255,255,0.03)', padding: '16px' }}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                                                    <span style={{ fontSize: '14px', fontWeight: 600, color: 'white' }}>{deal.name}</span>
                                                    <span className={`badge ${getHealthBadge(deal.health)}`}>{deal.health.replace(/_/g, ' ')}</span>
                                                </div>
                                                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>
                                                    {formatCurrency(deal.amount)} • {deal.stage.replace(/_/g, ' ')} • {deal.days_in_stage} days in stage
                                                </div>
                                                {deal.risk_factors?.length > 0 && (
                                                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                                                        {deal.risk_factors.map((factor, idx) => (
                                                            <span key={idx} className="badge badge-danger" style={{ fontSize: '10px' }}>{factor}</span>
                                                        ))}
                                                    </div>
                                                )}
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Coaching Tab */}
                    {activeTab === 'coaching' && (
                        <div className="animate-fade-in">
                            {performance.coaching_recommendations?.length > 0 ? (
                                <div style={{ display: 'grid', gap: '16px' }}>
                                    {performance.coaching_recommendations.map((rec) => (
                                        <div key={rec.rep_id} className="card">
                                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px' }}>
                                                <div>
                                                    <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white' }}>{rec.rep_name}</h3>
                                                    <div style={{ fontSize: '13px', color: '#94a3b8' }}>Focus Area: {rec.focus_area}</div>
                                                </div>
                                                <span className={`badge ${rec.priority === 'high' ? 'badge-danger' : rec.priority === 'medium' ? 'badge-warning' : 'badge-info'}`}>
                                                    {rec.priority} priority
                                                </span>
                                            </div>
                                            <p style={{ color: '#cbd5e1', lineHeight: '1.6', marginBottom: '16px' }}>{rec.recommendation}</p>

                                            <div style={{ marginBottom: '16px', fontSize: '13px' }}>
                                                <span style={{ color: '#94a3b8' }}>Expected Impact: </span>
                                                <span style={{ color: '#22c55e', fontWeight: 600 }}>{rec.expected_impact}</span>
                                            </div>

                                            {rec.action_items?.length > 0 && (
                                                <div style={{ background: 'rgba(255,255,255,0.03)', padding: '16px', borderRadius: '8px' }}>
                                                    <h4 style={{ fontSize: '12px', color: '#64748b', fontWeight: 700, textTransform: 'uppercase', marginBottom: '8px' }}>Action Items</h4>
                                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                                        {rec.action_items.map((item, idx) => (
                                                            <div key={idx} style={{ display: 'flex', gap: '8px', fontSize: '13px', color: '#cbd5e1' }}>
                                                                <span style={{ color: '#38bdf8' }}>•</span>
                                                                {item}
                                                            </div>
                                                        ))}
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <div className="empty-state">
                                    <div className="empty-state-icon" style={{ color: '#22c55e' }}>{Icons.check}</div>
                                    <h3 className="empty-state-title">All Systems Go</h3>
                                    <p className="empty-state-description">No coaching recommendations at this time. All reps are performing well.</p>
                                </div>
                            )}
                        </div>
                    )}
                </>
            ) : null}
        </div>
    );
}
