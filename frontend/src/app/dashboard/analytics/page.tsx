'use client';

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import Link from 'next/link';
import { getToken } from '@/lib/api';

// Types
interface KPI {
    id: string;
    name: string;
    description: string;
    current_value: number;
    previous_value: number;
    change_percent: number;
    target: number | null;
    status: 'normal' | 'warning' | 'critical';
    unit: string;
    format_type: string;
    trend_direction: 'up' | 'down';
}

interface Insight {
    id: string;
    title: string;
    description: string;
    category: string;
    priority: string;
    recommended_actions: string[];
    confidence: number;
}

interface Trend {
    metric_name: string;
    direction: 'up' | 'down' | 'stable';
    slope: number;
    confidence: number;
    period_days: number;
    forecast_next_value: number | null;
}

// Helper functions
function formatValue(value: number, format: string, unit: string): string {
    if (value === undefined || value === null) return '-';
    if (format === 'currency') {
        return `${unit}${value.toLocaleString()}`;
    } else if (format === 'percentage') {
        return `${value.toFixed(1)}${unit}`;
    } else {
        return `${value.toLocaleString()}${unit}`;
    }
}

function getStatusColor(status: string): string {
    switch (status) {
        case 'critical': return '#f43f5e';
        case 'warning': return '#f59e0b';
        default: return '#22c55e';
    }
}

function getCategoryColor(category: string): string {
    switch (category) {
        case 'opportunity': return '#22c55e';
        case 'risk': return '#f43f5e';
        case 'trend': return '#3b82f6';
        case 'anomaly': return '#f59e0b';
        default: return '#6366f1';
    }
}

function getPriorityBadge(priority: string): { bg: string; text: string } {
    switch (priority) {
        case 'critical': return { bg: 'bg-red-500/20', text: 'text-red-400' };
        case 'high': return { bg: 'bg-orange-500/20', text: 'text-orange-400' };
        case 'medium': return { bg: 'bg-yellow-500/20', text: 'text-yellow-400' };
        default: return { bg: 'bg-gray-500/20', text: 'text-gray-400' };
    }
}

// KPI Card Component
function KPICard({ kpi }: { kpi: KPI }) {
    const isPositive = kpi.trend_direction === 'up'
        ? kpi.change_percent >= 0
        : kpi.change_percent <= 0;

    return (
        <div className="bg-gray-900/50 rounded-2xl border border-white/10 p-6 hover:border-purple-500/50 transition-all">
            <div className="flex items-start justify-between mb-4">
                <div>
                    <h3 className="text-gray-400 text-sm font-medium">{kpi.name}</h3>
                    <div className="text-3xl font-bold text-white mt-1">
                        {formatValue(kpi.current_value, kpi.format_type, kpi.unit)}
                    </div>
                </div>
                <div
                    className="w-3 h-3 rounded-full"
                    style={{ backgroundColor: getStatusColor(kpi.status) }}
                    title={kpi.status}
                />
            </div>

            <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <span className={`text-sm font-medium ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
                        {kpi.change_percent >= 0 ? '+' : ''}{kpi.change_percent?.toFixed(1)}%
                    </span>
                    <span className="text-gray-500 text-sm">vs last period</span>
                </div>

                {kpi.target && (
                    <div className="text-xs text-gray-500">
                        Target: {formatValue(kpi.target, kpi.format_type, kpi.unit)}
                    </div>
                )}
            </div>

            {/* Progress bar to target */}
            {kpi.target && (
                <div className="mt-4">
                    <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                        <div
                            className="h-full transition-all duration-500"
                            style={{
                                width: `${Math.min(100, (kpi.current_value / kpi.target) * 100)}%`,
                                backgroundColor: getStatusColor(kpi.status),
                            }}
                        />
                    </div>
                </div>
            )}
        </div>
    );
}

// Insight Card Component
function InsightCard({ insight }: { insight: Insight }) {
    const [expanded, setExpanded] = useState(false);
    const priorityStyle = getPriorityBadge(insight.priority);

    return (
        <div className="bg-gray-900/50 rounded-xl border border-white/10 p-5 hover:border-purple-500/50 transition-all">
            <div className="flex items-start gap-3 mb-3">
                <div
                    className="w-10 h-10 rounded-lg flex items-center justify-center text-lg"
                    style={{ backgroundColor: `${getCategoryColor(insight.category)}20` }}
                >
                    {insight.category === 'opportunity' && '🚀'}
                    {insight.category === 'risk' && '⚠️'}
                    {insight.category === 'trend' && '📈'}
                    {insight.category === 'anomaly' && '🔍'}
                </div>
                <div className="flex-1">
                    <div className="flex items-center justify-between mb-1">
                        <h3 className="font-semibold text-white">{insight.title}</h3>
                        <span className={`px-2 py-0.5 rounded text-xs font-medium ${priorityStyle.bg} ${priorityStyle.text}`}>
                            {insight.priority}
                        </span>
                    </div>
                    <p className="text-sm text-gray-400">{insight.description}</p>
                </div>
            </div>

            {/* Actions */}
            <button
                onClick={() => setExpanded(!expanded)}
                className="text-purple-400 text-sm font-medium hover:text-purple-300 transition-colors"
            >
                {expanded ? 'Hide' : 'Show'} {insight.recommended_actions?.length || 0} recommendations
            </button>

            {expanded && (
                <div className="mt-3 space-y-2">
                    {insight.recommended_actions?.map((action, i) => (
                        <div key={i} className="flex items-center gap-2 text-sm text-gray-400">
                            <span className="text-purple-400">→</span>
                            {action}
                        </div>
                    ))}
                </div>
            )}

            {/* Confidence */}
            <div className="mt-3 flex items-center gap-2">
                <div className="h-1 flex-1 bg-gray-800 rounded-full overflow-hidden">
                    <div
                        className="h-full bg-purple-500"
                        style={{ width: `${(insight.confidence || 0) * 100}%` }}
                    />
                </div>
                <span className="text-xs text-gray-500">
                    {((insight.confidence || 0) * 100).toFixed(0)}% confidence
                </span>
            </div>
        </div>
    );
}

// Trend Card Component
function TrendCard({ trend }: { trend: Trend }) {
    return (
        <div className="bg-gray-900/50 rounded-xl border border-white/10 p-4 hover:border-purple-500/50 transition-all">
            <div className="flex items-center justify-between mb-2">
                <span className="text-gray-400 text-sm capitalize">{trend.metric_name?.replace('_', ' ') || 'Metric'}</span>
                <span className={`text-lg ${trend.direction === 'up' ? 'text-green-400' :
                    trend.direction === 'down' ? 'text-red-400' :
                        'text-gray-400'
                    }`}>
                    {trend.direction === 'up' ? '↗' : trend.direction === 'down' ? '↘' : '→'}
                </span>
            </div>

            <div className="flex items-center gap-2">
                <span className="text-white font-medium">
                    {trend.forecast_next_value?.toLocaleString() || 'N/A'}
                </span>
                <span className="text-gray-500 text-xs">forecast</span>
            </div>

            <div className="mt-2 text-xs text-gray-500">
                {((trend.confidence || 0) * 100).toFixed(0)}% confidence
            </div>
        </div>
    );
}

// Quick Actions Component
function QuickActions() {
    return (
        <div className="bg-gray-900/50 rounded-2xl border border-white/10 p-6">
            <h3 className="text-white font-semibold mb-4">Quick Actions</h3>

            <div className="space-y-3">
                <Link
                    href="/dashboard/analytics/dashboards"
                    className="flex items-center gap-3 p-3 rounded-lg hover:bg-white/5 transition-colors"
                >
                    <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                        📊
                    </div>
                    <div>
                        <div className="text-white font-medium text-sm">View Dashboards</div>
                        <div className="text-gray-500 text-xs">Browse pre-built dashboards</div>
                    </div>
                </Link>

                <Link
                    href="/dashboard/analytics/reports"
                    className="flex items-center gap-3 p-3 rounded-lg hover:bg-white/5 transition-colors"
                >
                    <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                        📄
                    </div>
                    <div>
                        <div className="text-white font-medium text-sm">Generate Report</div>
                        <div className="text-gray-500 text-xs">Create custom reports</div>
                    </div>
                </Link>

                <Link
                    href="/dashboard/analytics/insights"
                    className="flex items-center gap-3 p-3 rounded-lg hover:bg-white/5 transition-colors"
                >
                    <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
                        💡
                    </div>
                    <div>
                        <div className="text-white font-medium text-sm">AI Insights</div>
                        <div className="text-gray-500 text-xs">Get intelligent recommendations</div>
                    </div>
                </Link>

                <Link
                    href="/dashboard/analytics/alerts"
                    className="flex items-center gap-3 p-3 rounded-lg hover:bg-white/5 transition-colors"
                >
                    <div className="w-10 h-10 rounded-lg bg-orange-500/20 flex items-center justify-center">
                        🔔
                    </div>
                    <div>
                        <div className="text-white font-medium text-sm">Configure Alerts</div>
                        <div className="text-gray-500 text-xs">Set up notifications</div>
                    </div>
                </Link>
            </div>
        </div>
    );
}

// Main Analytics Page
export default function AnalyticsPage() {
    const [timeRange, setTimeRange] = useState<'7d' | '30d' | '90d'>('30d');
    const [data, setData] = useState<any>(null); // Store full report
    const [isLoading, setIsLoading] = useState(true);

    const fetchData = useCallback(async () => {
        setIsLoading(true);
        try {
            const token = getToken();
            const headers: any = {};
            if (token) headers['Authorization'] = `Bearer ${token}`;

            const days = timeRange === '7d' ? 7 : timeRange === '90d' ? 90 : 30;
            // Fetch insights which aggregates KPIs, trends, and anomalies
            const res = await fetch(`/api/v1/analytics/insights?days=${days}`, { headers });

            if (res.ok) {
                const json = await res.json();
                setData(json);
            }
        } catch (error) {
            console.error('Failed to fetch analytics', error);
        } finally {
            setIsLoading(false);
        }
    }, [timeRange]);

    useEffect(() => {
        fetchData();
    }, [fetchData]);

    const kpis: KPI[] = data?.kpis || [];
    const insights: Insight[] = data?.key_insights || [];
    const trends: Trend[] = data?.trends || [];
    const executiveSummary = data?.executive_summary || '';

    return (
        <div className="min-h-screen bg-gray-950 p-8">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
                <div>
                    <h1 className="text-3xl font-bold text-white mb-2">Analytics Dashboard</h1>
                    <p className="text-gray-400">AI-powered insights and business intelligence</p>
                </div>

                <div className="flex items-center gap-4">
                    {/* Time Range Selector */}
                    <div className="flex bg-gray-900/50 rounded-lg p-1">
                        {(['7d', '30d', '90d'] as const).map((range) => (
                            <button
                                key={range}
                                onClick={() => setTimeRange(range)}
                                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${timeRange === range
                                    ? 'bg-purple-600 text-white'
                                    : 'text-gray-400 hover:text-white'
                                    }`}
                            >
                                {range}
                            </button>
                        ))}
                    </div>

                    <button
                        onClick={fetchData}
                        className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-sm font-medium transition-colors"
                    >
                        🔄 Refresh
                    </button>

                    <button className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-sm font-medium transition-colors">
                        📥 Export
                    </button>
                </div>
            </div>

            {isLoading ? (
                <div className="text-center py-20 text-gray-500">Loading analytics...</div>
            ) : (
                <>
                    {/* KPI Grid */}
                    <section className="mb-8">
                        <h2 className="text-lg font-semibold text-white mb-4">Key Performance Indicators</h2>
                        {kpis.length > 0 ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
                                {kpis.map((kpi) => (
                                    <KPICard key={kpi.id} kpi={kpi} />
                                ))}
                            </div>
                        ) : (
                            <div className="text-gray-500">No KPIs available for this period.</div>
                        )}
                    </section>

                    {/* Main Content Grid */}
                    <div className="grid grid-cols-12 gap-6">
                        {/* AI Insights */}
                        <div className="col-span-12 lg:col-span-8">
                            <div className="flex items-center justify-between mb-4">
                                <h2 className="text-lg font-semibold text-white">AI-Powered Insights</h2>
                                <Link
                                    href="/dashboard/analytics/insights"
                                    className="text-purple-400 text-sm hover:text-purple-300 transition-colors"
                                >
                                    View all →
                                </Link>
                            </div>
                            <div className="space-y-4">
                                {insights.length > 0 ? insights.map((insight) => (
                                    <InsightCard key={insight.id} insight={insight} />
                                )) : (
                                    <div className="text-gray-500">No insights generated for this period.</div>
                                )}
                            </div>
                        </div>

                        {/* Sidebar */}
                        <div className="col-span-12 lg:col-span-4 space-y-6">
                            {/* Trends */}
                            <div>
                                <h2 className="text-lg font-semibold text-white mb-4">Trend Forecasts</h2>
                                {trends.length > 0 ? (
                                    <div className="grid grid-cols-2 gap-3">
                                        {trends.map((trend) => (
                                            <TrendCard key={trend.metric_name} trend={trend} />
                                        ))}
                                    </div>
                                ) : (
                                    <div className="text-gray-500">No trends detected.</div>
                                )}
                            </div>

                            {/* Quick Actions */}
                            <QuickActions />
                        </div>
                    </div>

                    {/* Summary Banner */}
                    {executiveSummary && (
                        <div className="mt-8 bg-gradient-to-r from-purple-600/20 to-pink-600/20 rounded-2xl border border-purple-500/30 p-6">
                            <div className="flex items-center gap-4">
                                <div className="text-4xl">📊</div>
                                <div className="flex-1">
                                    <h3 className="text-white font-semibold mb-1">Executive Summary</h3>
                                    <p className="text-gray-300 text-sm">
                                        {executiveSummary}
                                    </p>
                                </div>
                                <button className="px-6 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg font-medium transition-colors">
                                    Full Report
                                </button>
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
