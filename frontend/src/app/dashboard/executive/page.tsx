'use client';
import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { getToken } from '@/lib/api';

// Types
interface DashboardData {
    period: string;
    generated_at: string;
    overall_health_score: number;
    metrics: Record<string, any[]>;
    summary: string;
    insights: any[];
    actions: any[];
    questions: any[];
    anomalies: any[];
}

// Icons
const Icons = {
    zap: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>,
    lightbulb: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="9" y1="18" x2="15" y2="18"></line><line x1="10" y1="22" x2="14" y2="22"></line><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 16.5 8 4.5 4.5 0 0 0 12 3.5 4.5 4.5 0 0 0 7.5 8c0 1.57.74 2.82 1.5 3.5.76.76 1.23 1.52 1.4 2.5"></path></svg>,
    refresh: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="23 4 23 10 17 10"></polyline><polyline points="1 20 1 14 7 14"></polyline><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path></svg>,
    target: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"></circle><circle cx="12" cy="12" r="6"></circle><circle cx="12" cy="12" r="2"></circle></svg>,
    helpCircle: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"></circle><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>,
    alertTriangle: <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>,
};

const categoryIcons: Record<string, any> = {
    financial: '💰',
    sales: '📈',
    operations: '⚙️',
    customer: '👥',
    hr: '👔'
};

const trendIcons: Record<string, any> = {
    up: '↑',
    down: '↓',
    neutral: '→'
};

const severityBadges: Record<string, string> = {
    critical: 'badge-danger',
    high: 'badge-danger',
    medium: 'badge-warning',
    low: 'badge-info',
    warning: 'badge-warning'
};

export default function ExecutiveDashboardPage() {
    const [dashboard, setDashboard] = useState<DashboardData | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [activeCategory, setActiveCategory] = useState<string>("financial");
    const [period, setPeriod] = useState<string>("monthly");

    // Analysis State
    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [analysisReport, setAnalysisReport] = useState<string | null>(null);
    const [showReportModal, setShowReportModal] = useState(false);

    const categories = ['financial', 'sales', 'operations', 'customer', 'hr'];

    // Fetch dashboard data
    const fetchDashboard = async () => {
        setIsLoading(true);
        try {
            const response = await fetch('/api/v1/advanced-agents/executive-dashboard', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ period }),
            });

            if (response.ok) {
                const data = await response.json();
                setDashboard(data);
            }
        } catch (error) {
            console.error('Failed to fetch dashboard:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const generateAnalysis = async () => {
        setIsAnalyzing(true);
        setAnalysisReport(null);
        try {
            const response = await fetch('/api/v1/analysis/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ focus_area: "executive_summary" }),
            });

            if (response.ok) {
                const data = await response.json();
                setAnalysisReport(data.report);
                setShowReportModal(true);
            } else {
                console.error('Failed to generate analysis');
            }
        } catch (error) {
            console.error('Error generating analysis:', error);
        } finally {
            setIsAnalyzing(false);
        }
    };

    useEffect(() => {
        fetchDashboard();
    }, [period]);

    // ... (formatting functions)
    const formatCurrency = (value: number) => {
        if (value >= 1000000) return `$${(value / 1000000).toFixed(1)}M`;
        if (value >= 1000) return `$${(value / 1000).toFixed(0)}K`;
        return `$${value.toFixed(0)}`;
    };

    const formatValue = (value: number, unit: string) => {
        if (unit === 'currency') return formatCurrency(value);
        if (unit === 'percentage') return `${value.toFixed(1)}%`;
        if (unit === 'days') return `${value.toFixed(1)} days`;
        return value.toFixed(value % 1 === 0 ? 0 : 1);
    };

    const getHealthColor = (score: number) => {
        if (score >= 80) return "#10b981";
        if (score >= 60) return "#3b82f6";
        if (score >= 40) return "#f59e0b";
        return "#ef4444";
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Executive Dashboard</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>AI-powered insights and real-time metrics</p>
                </div>

                <div style={{ display: 'flex', gap: '12px' }}>
                    <select
                        value={period}
                        onChange={(e) => setPeriod(e.target.value)}
                        className="input"
                        style={{ width: 'auto' }}
                    >
                        <option value="daily">Daily</option>
                        <option value="weekly">Weekly</option>
                        <option value="monthly">Monthly</option>
                    </select>

                    <button
                        onClick={generateAnalysis}
                        disabled={isAnalyzing}
                        className="btn btn-primary"
                        style={{ display: 'flex', alignItems: 'center', gap: '8px' }}
                    >
                        {isAnalyzing ? <span className="animate-spin">{Icons.zap}</span> : Icons.lightbulb}
                        Generate Deep Analysis
                    </button>

                    <button
                        onClick={fetchDashboard}
                        disabled={isLoading}
                        className="btn btn-secondary"
                    >
                        {isLoading ? <span className="animate-spin">{Icons.refresh}</span> : Icons.refresh}
                        Refresh
                    </button>
                </div>
            </div>

            {/* Analysis Report Modal */}
            {showReportModal && analysisReport && (
                <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={() => setShowReportModal(false)}>
                    <div
                        className="bg-gray-900 border border-gray-700 rounded-xl w-full max-w-4xl max-h-[85vh] overflow-hidden flex flex-col shadow-2xl animate-scale-in"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="p-6 border-b border-gray-800 flex justify-between items-center bg-gray-900/50">
                            <h2 className="text-xl font-bold text-white flex items-center gap-2">
                                {Icons.lightbulb} Deep Strategic Analysis
                            </h2>
                            <button onClick={() => setShowReportModal(false)} className="text-gray-400 hover:text-white transition-colors">
                                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                            </button>
                        </div>
                        <div className="p-8 overflow-y-auto custom-scrollbar prose prose-invert max-w-none">
                            <ReactMarkdown
                                components={{
                                    h1: ({ node, ...props }) => <h1 style={{ color: '#38bdf8', fontSize: '24px', marginBottom: '16px', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '8px' }} {...props} />,
                                    h2: ({ node, ...props }) => <h2 style={{ color: 'white', fontSize: '20px', marginTop: '24px', marginBottom: '12px' }} {...props} />,
                                    h3: ({ node, ...props }) => <h3 style={{ color: '#94a3b8', fontSize: '16px', marginTop: '16px', marginBottom: '8px', textTransform: 'uppercase', letterSpacing: '0.05em' }} {...props} />,
                                    ul: ({ node, ...props }) => <ul style={{ paddingLeft: '20px', marginBottom: '16px', color: '#cbd5e1' }} {...props} />,
                                    li: ({ node, ...props }) => <li style={{ marginBottom: '4px' }} {...props} />,
                                    p: ({ node, ...props }) => <p style={{ marginBottom: '12px', lineHeight: '1.7', color: '#cbd5e1' }} {...props} />,
                                    strong: ({ node, ...props }) => <strong style={{ color: 'white', fontWeight: 600 }} {...props} />,
                                }}
                            >
                                {analysisReport}
                            </ReactMarkdown>
                        </div>
                        <div className="p-4 border-t border-gray-800 bg-gray-900/50 flex justify-end">
                            <button onClick={() => setShowReportModal(false)} className="btn btn-secondary">Close Report</button>
                        </div>
                    </div>
                </div>
            )}

            {isLoading && !dashboard ? (
                <div className="card" style={{ padding: '64px', textAlign: 'center', color: '#64748b' }}>
                    <div className="animate-spin" style={{ width: '32px', height: '32px', border: '3px solid rgba(255,255,255,0.1)', borderTopColor: '#38bdf8', borderRadius: '50%', margin: '0 auto 16px' }}></div>
                    Loading executive insights...
                </div>
            ) : dashboard ? (
                <>
                    {/* ... (rest of the dashboard content) */}
                    {/* Health Score & Summary */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '24px', marginBottom: '32px' }}>
                        {/* Health Score */}
                        <div style={{ gridColumn: 'span 12' }} className="lg:col-span-4">
                            <div className="metric-card" style={{ height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
                                <div className="metric-label" style={{ marginBottom: '16px' }}>Organization Health</div>
                                <div style={{ position: 'relative', width: '160px', height: '160px' }}>
                                    <svg width="160" height="160" viewBox="0 0 160 160" style={{ transform: 'rotate(-90deg)' }}>
                                        <circle
                                            cx="80"
                                            cy="80"
                                            r="70"
                                            stroke="#1e293b"
                                            strokeWidth="12"
                                            fill="none"
                                        />
                                        <circle
                                            cx="80"
                                            cy="80"
                                            r="70"
                                            stroke={getHealthColor(dashboard.overall_health_score)}
                                            strokeWidth="12"
                                            fill="none"
                                            strokeDasharray={`${(dashboard.overall_health_score / 100) * 440} 440`}
                                            strokeLinecap="round"
                                            style={{ transition: 'stroke-dasharray 1s ease' }}
                                        />
                                    </svg>
                                    <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column' }}>
                                        <span style={{ fontSize: '48px', fontWeight: 800, color: 'white' }}>
                                            {dashboard.overall_health_score.toFixed(0)}
                                        </span>
                                        <span style={{ fontSize: '13px', color: '#94a3b8' }}>Score</span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Summary */}
                        <div style={{ gridColumn: 'span 12' }} className="lg:col-span-8">
                            <div className="card" style={{ height: '100%' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px' }}>
                                    <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white' }}>Executive Summary</h3>
                                    <div style={{ display: 'flex', gap: '12px' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px' }}>
                                            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#ef4444' }}></span>
                                            <span style={{ color: '#94a3b8' }}>{dashboard.anomalies.filter(a => a.severity === 'critical').length} Critical</span>
                                        </div>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px' }}>
                                            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#f59e0b' }}></span>
                                            <span style={{ color: '#94a3b8' }}>{dashboard.anomalies.filter(a => a.severity === 'warning').length} Warnings</span>
                                        </div>
                                    </div>
                                </div>
                                <p style={{ color: '#cbd5e1', lineHeight: '1.6', fontSize: '14px' }}>{dashboard.summary}</p>
                            </div>
                        </div>
                    </div>

                    {/* Category Tabs */}
                    <div style={{ display: 'flex', gap: '8px', marginBottom: '24px', overflowX: 'auto', paddingBottom: '4px' }}>
                        {categories.map((category) => (
                            <button
                                key={category}
                                onClick={() => setActiveCategory(category)}
                                className={`btn ${activeCategory === category ? 'btn-primary' : 'btn-secondary'}`}
                                style={{ borderRadius: '20px', whiteSpace: 'nowrap' }}
                            >
                                {categoryIcons[category]} {category.charAt(0).toUpperCase() + category.slice(1)}
                            </button>
                        ))}
                    </div>

                    {/* Metrics Grid */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '24px', marginBottom: '32px' }}>
                        {dashboard.metrics[activeCategory as keyof typeof dashboard.metrics]?.map((metric) => (
                            <div key={metric.name} className="metric-card">
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                                    <span className="metric-label">{metric.name}</span>
                                    {metric.target_status && (
                                        <span className={`badge ${metric.target_status === 'on_track' ? 'badge-success' :
                                            metric.target_status === 'at_risk' ? 'badge-warning' :
                                                'badge-danger'
                                            }`} style={{ fontSize: '10px' }}>
                                            {metric.target_status.replace('_', ' ')}
                                        </span>
                                    )}
                                </div>

                                <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
                                    <span className="metric-value">{formatValue(metric.value, metric.unit)}</span>
                                    {metric.change_percent !== 0 && (
                                        <span className="metric-trend" style={{
                                            color: metric.trend === 'up' ? '#10b981' : metric.trend === 'down' ? '#ef4444' : '#94a3b8',
                                            display: 'flex', alignItems: 'center', gap: '2px'
                                        }}>
                                            {trendIcons[metric.trend]}
                                            {Math.abs(metric.change_percent).toFixed(1)}%
                                        </span>
                                    )}
                                </div>

                                {metric.target && (
                                    <div style={{ marginTop: '12px' }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b', marginBottom: '4px' }}>
                                            <span>Target: {formatValue(metric.target, metric.unit)}</span>
                                            <span>{((metric.value / metric.target) * 100).toFixed(0)}%</span>
                                        </div>
                                        <div style={{ height: '4px', background: 'rgba(255,255,255,0.1)', borderRadius: '2px', overflow: 'hidden' }}>
                                            <div
                                                style={{
                                                    height: '100%',
                                                    width: `${Math.min((metric.value / metric.target) * 100, 100)}%`,
                                                    background: metric.value >= metric.target ? '#22c55e' : metric.value >= metric.target * 0.8 ? '#f59e0b' : '#ef4444',
                                                    borderRadius: '2px'
                                                }}
                                            />
                                        </div>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>

                    {/* Insights & Actions Grid */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '24px' }}>
                        {/* AI Insights */}
                        <div style={{ gridColumn: 'span 12' }} className="lg:col-span-4">
                            <div className="card" style={{ height: '100%' }}>
                                <h3 className="section-title" style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    {Icons.lightbulb} AI Insights
                                </h3>
                                {dashboard.insights.length > 0 ? (
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        {dashboard.insights.map((insight) => (
                                            <div key={insight.id} className="card card-hover" style={{ padding: '16px', background: 'rgba(255,255,255,0.03)' }}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                                                    <span style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{insight.title}</span>
                                                    <span className={`badge ${severityBadges[insight.severity]}`} style={{ fontSize: '10px' }}>{insight.severity}</span>
                                                </div>
                                                <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5' }}>{insight.description}</p>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <p style={{ color: '#64748b', fontSize: '13px' }}>No new insights detected.</p>
                                )}
                            </div>
                        </div>

                        {/* Recommended Actions */}
                        <div style={{ gridColumn: 'span 12' }} className="lg:col-span-4">
                            <div className="card" style={{ height: '100%' }}>
                                <h3 className="section-title" style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    {Icons.target} Recommended Actions
                                </h3>
                                {dashboard.actions.length > 0 ? (
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        {dashboard.actions.map((action, index) => (
                                            <div key={index} className="card card-hover" style={{ padding: '16px', background: 'rgba(255,255,255,0.03)' }}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                                                    <span style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{action.title}</span>
                                                    <span className={`badge ${action.priority === 'high' ? 'badge-danger' :
                                                        action.priority === 'medium' ? 'badge-warning' : 'badge-info'
                                                        }`} style={{ fontSize: '10px' }}>{action.priority}</span>
                                                </div>
                                                <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5', marginBottom: '8px' }}>{action.description}</p>
                                                <div style={{ fontSize: '11px', color: '#38bdf8', display: 'flex', alignItems: 'center', gap: '4px' }}>
                                                    {Icons.zap} Impact: {action.expected_impact}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <p style={{ color: '#64748b', fontSize: '13px' }}>No immediate actions required.</p>
                                )}
                            </div>
                        </div>

                        {/* Questions to Investigate */}
                        <div style={{ gridColumn: 'span 12' }} className="lg:col-span-4">
                            <div className="card" style={{ height: '100%' }}>
                                <h3 className="section-title" style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    {Icons.helpCircle} Questions to Investigate
                                </h3>
                                {dashboard.questions.length > 0 ? (
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        {dashboard.questions.map((question, index) => (
                                            <div key={index} className="card card-hover" style={{ padding: '16px', background: 'rgba(255,255,255,0.03)' }}>
                                                <div style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '4px' }}>{question.question}</div>
                                                <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5', marginBottom: '8px' }}>{question.context}</p>
                                                <div style={{ display: 'flex', gap: '8px' }}>
                                                    <span className={`badge ${question.priority === 'high' ? 'badge-danger' :
                                                        question.priority === 'medium' ? 'badge-warning' : 'badge-info'
                                                        }`} style={{ fontSize: '10px' }}>{question.priority} Priority</span>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <p style={{ color: '#64748b', fontSize: '13px' }}>No pending investigations.</p>
                                )}
                            </div>
                        </div>
                    </div>

                    {/* Anomalies */}
                    {dashboard.anomalies.length > 0 && (
                        <div style={{ marginTop: '24px' }}>
                            <div className="card">
                                <h3 className="section-title" style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    {Icons.alertTriangle} Anomalies Detected
                                </h3>
                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '16px' }}>
                                    {dashboard.anomalies.map((anomaly) => (
                                        <div key={anomaly.id} className="card card-hover" style={{ padding: '16px', background: 'rgba(255,255,255,0.03)', borderLeft: '4px solid #ef4444' }}>
                                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                                                <span style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{anomaly.title}</span>
                                                <span style={{ fontSize: '16px' }}>{categoryIcons[anomaly.category]}</span>
                                            </div>
                                            <p style={{ fontSize: '12px', color: '#cbd5e1', lineHeight: '1.5' }}>{anomaly.description}</p>
                                            {anomaly.requires_action && (
                                                <div style={{ marginTop: '8px', fontSize: '11px', color: '#ef4444', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '4px' }}>
                                                    {Icons.zap} ACTION REQUIRED
                                                </div>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Footer */}
                    <div style={{ marginTop: '32px', textAlign: 'center', fontSize: '12px', color: '#64748b' }}>
                        Generated at {new Date(dashboard.generated_at).toLocaleString()} • Period: {dashboard.period}
                    </div>
                </>
            ) : (
                <div className="card empty-state">
                    <div className="empty-state-icon">📊</div>
                    <h3 className="empty-state-title">Executive Dashboard</h3>
                    <p className="empty-state-description">Loading executive insights...</p>
                </div>
            )}
        </div>
    );
}
