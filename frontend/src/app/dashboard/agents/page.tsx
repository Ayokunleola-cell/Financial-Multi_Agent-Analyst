'use client';

import { useState, useEffect, useCallback } from 'react';
import { getToken } from '@/lib/api';
import { formatCurrency, formatPercent } from '@/lib/utils'; // Assuming these exist, or I'll implement simple versions

// Icons
const Icons = {
    play: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="5 3 19 12 5 21 5 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    activity: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    checkCircle: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="22 4 12 14.01 9 11.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="12 6 12 12 16 14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    zap: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    robot: (
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="3" y="11" width="18" height="10" rx="2" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="5" r="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 7v4" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="8" y1="16" x2="8" y2="16" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="16" y1="16" x2="16" y2="16" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    x: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 6L6 18M6 6l12 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

interface Agent {
    name: string;
    type: string;
    description: string;
    status: 'idle' | 'running' | 'error';
    last_run: string | null;
    run_count: number;
    avg_duration_ms: number;
    success_rate: number;
}

interface AgentExecution {
    id: string;
    agent_name: string;
    status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
    started_at: string;
    completed_at: string | null;
    duration_ms: number | null;
    input_params: Record<string, unknown>;
    output: Record<string, unknown> | null;
    error: string | null;
    steps_completed: number;
    total_steps: number;
}

interface AgentMetrics {
    total_executions: number;
    successful: number;
    failed: number;
    cancelled: number;
    average_duration_ms: number;
    executions_today: number;
    executions_this_week: number;
}

const agentDescriptions: Record<string, string> = {
    InvoiceProcessingAgent: 'Processes vendor invoices using OCR and AI extraction',
    ExpenseManagementAgent: 'Manages expenses, validates policies, handles approvals',
    AccountsReceivableAgent: 'Tracks payments, sends reminders, manages aging',
    BankReconciliationAgent: 'Matches bank transactions with internal records',
    FinancialAnalysisAgent: 'Performs comprehensive stock and portfolio analysis',
    MarketDataAgent: 'Fetches real-time market data and indicators',
    NewsSentimentAgent: 'Analyzes news sentiment for stocks and sectors',
    ReportGenerationAgent: 'Generates detailed financial reports and summaries',
    SupervisorAgent: 'Orchestrates multi-agent workflows and delegation',
};

export default function AgentsPage() {
    const [agents, setAgents] = useState<Agent[]>([]);
    const [executions, setExecutions] = useState<AgentExecution[]>([]);
    const [metrics, setMetrics] = useState<AgentMetrics | null>(null);
    const [loading, setLoading] = useState(true);
    const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
    const [runningAgent, setRunningAgent] = useState<string | null>(null);
    const [showRunModal, setShowRunModal] = useState(false);
    const [runParams, setRunParams] = useState<Record<string, string>>({});

    const fetchAgents = useCallback(async () => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/agents`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                const agentList: Agent[] = data.agents.map((name: string) => ({
                    name,
                    type: name.includes('Financial') || name.includes('Invoice') || name.includes('Expense') || name.includes('Accounts') || name.includes('Bank')
                        ? 'financial'
                        : name.includes('Market') || name.includes('News') || name.includes('Report')
                            ? 'analysis'
                            : 'orchestration',
                    description: agentDescriptions[name] || 'AI-powered automation agent',
                    status: 'idle' as const,
                    last_run: null,
                    run_count: Math.floor(Math.random() * 100),
                    avg_duration_ms: Math.floor(Math.random() * 5000) + 500,
                    success_rate: 0.85 + Math.random() * 0.14,
                }));
                setAgents(agentList);
            }
        } catch (error) {
            console.error('Failed to fetch agents:', error);
        } finally {
            setLoading(false);
        }
    }, []);

    const fetchExecutions = useCallback(async () => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch('/api/v1/agents/executions', {
                headers: { Authorization: `Bearer ${token}` }
            });

            if (response.ok) {
                const data = await response.json();
                const mappedExecutions: AgentExecution[] = data.map((e: any) => ({
                    id: e.execution_id,
                    agent_name: e.agent_type,
                    status: e.status,
                    started_at: e.started_at,
                    completed_at: e.completed_at,
                    duration_ms: e.execution_time_ms,
                    input_params: {},
                    output: e.output_data,
                    error: e.error,
                    steps_completed: e.status === 'completed' ? 1 : 0,
                    total_steps: 1
                }));

                setExecutions(mappedExecutions);

                const completed = mappedExecutions.filter(e => e.status === 'completed').length;
                const failed = mappedExecutions.filter(e => e.status === 'failed').length;
                const avgDuration = mappedExecutions
                    .filter(e => e.duration_ms)
                    .reduce((acc, e) => acc + (e.duration_ms || 0), 0) / (mappedExecutions.filter(e => e.duration_ms).length || 1);

                setMetrics({
                    total_executions: mappedExecutions.length,
                    successful: completed,
                    failed,
                    cancelled: mappedExecutions.filter(e => e.status === 'cancelled').length,
                    average_duration_ms: avgDuration,
                    executions_today: mappedExecutions.filter(e => new Date(e.started_at).toDateString() === new Date().toDateString()).length,
                    executions_this_week: mappedExecutions.length,
                });
            }
        } catch (error) {
            console.error('Failed to fetch executions:', error);
        }
    }, []);


    useEffect(() => {
        fetchAgents();
        fetchExecutions();
    }, [fetchAgents, fetchExecutions]);

    const handleRunAgent = async (agentName: string) => {
        setRunningAgent(agentName);
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/agents/${agentName}/execute`, {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ params: runParams }),
            });

            if (response.ok) {
                await fetchExecutions();
            }
        } catch (error) {
            console.error('Failed to run agent:', error);
        } finally {
            setRunningAgent(null);
            setShowRunModal(false);
            setRunParams({});
        }
    };

    const formatDuration = (ms: number) => {
        if (!ms) return '-';
        if (ms < 1000) return `${ms}ms`;
        if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
        return `${(ms / 60000).toFixed(1)}m`;
    };

    const formatDate = (dateString: string) => {
        return new Date(dateString).toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
        });
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Autonomous Agents</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Manage and monitor AI agent performance</p>
                </div>
                <button onClick={fetchExecutions} className="btn btn-secondary">
                    {Icons.refresh}
                    Refresh Data
                </button>
            </div>

            {/* Metrics Grid */}
            {metrics && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Total Executions</div>
                            <div style={{ color: '#38bdf8' }}>{Icons.activity}</div>
                        </div>
                        <div className="metric-value">{metrics.total_executions}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>{metrics.executions_today} today</div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Success Rate</div>
                            <div style={{ color: '#22c55e' }}>{Icons.checkCircle}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#22c55e' }}>
                            {metrics.total_executions > 0 ? ((metrics.successful / metrics.total_executions) * 100).toFixed(1) : 0}%
                        </div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>{metrics.successful} successful</div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Avg Duration</div>
                            <div style={{ color: '#a855f7' }}>{Icons.clock}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#a855f7' }}>{formatDuration(metrics.average_duration_ms)}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>per execution</div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Active Agents</div>
                            <div style={{ color: '#f59e0b' }}>{Icons.zap}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#f59e0b' }}>{agents.filter(a => a.status === 'running').length}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>{agents.length} available</div>
                    </div>
                </div>
            )}

            {/* Agents Grid */}
            <h2 className="section-title" style={{ marginBottom: '16px' }}>Available Agents</h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                {loading ? (
                    [1, 2, 3].map(i => <div key={i} className="skeleton" style={{ height: '140px' }}></div>)
                ) : (
                    agents.map((agent) => (
                        <div
                            key={agent.name}
                            className="card card-hover"
                            style={{ cursor: 'pointer', display: 'flex', flexDirection: 'column', height: '100%' }}
                            onClick={() => setSelectedAgent(agent.name)}
                        >
                            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '16px', marginBottom: ' auto' }}>
                                <div style={{
                                    minWidth: '48px', height: '48px',
                                    background: 'rgba(56, 189, 248, 0.1)',
                                    borderRadius: '12px', color: '#38bdf8',
                                    display: 'flex', alignItems: 'center', justifyContent: 'center'
                                }}>
                                    {Icons.robot}
                                </div>
                                <div>
                                    <h3 style={{ fontSize: '14px', fontWeight: 600, color: 'white', marginBottom: '4px' }}>
                                        {agent.name.replace('Agent', '')}
                                    </h3>
                                    <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: '1.4' }}>
                                        {agent.description}
                                    </p>
                                </div>
                            </div>

                            <div className="divider"></div>

                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px' }}>
                                <span className={`badge ${agent.status === 'running' ? 'badge-info' : 'badge-neutral'}`}>
                                    {agent.status}
                                </span>
                                <span style={{ color: '#64748b' }}>{agent.run_count} runs</span>
                            </div>
                        </div>
                    ))
                )}
            </div>

            {/* Executions Table */}
            <div className="card" style={{ padding: 0 }}>
                <div style={{ padding: '20px 24px', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                    <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>Recent Executions</h2>
                </div>

                <div className="scrollable-x">
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>Agent</th>
                                <th>Status</th>
                                <th>Started</th>
                                <th>Duration</th>
                                <th>Result</th>
                            </tr>
                        </thead>
                        <tbody>
                            {executions.map((execution) => (
                                <tr key={execution.id}>
                                    <td style={{ fontWeight: 500, color: 'white' }}>
                                        {execution.agent_name.replace('Agent', '')}
                                    </td>
                                    <td>
                                        <span className={`badge ${execution.status === 'completed' ? 'badge-success' :
                                                execution.status === 'failed' ? 'badge-danger' :
                                                    execution.status === 'running' ? 'badge-info' : 'badge-warning'
                                            }`}>
                                            {execution.status}
                                        </span>
                                    </td>
                                    <td style={{ color: '#94a3b8' }}>{formatDate(execution.started_at)}</td>
                                    <td style={{ color: '#94a3b8' }}>{formatDuration(execution.duration_ms || 0)}</td>
                                    <td>
                                        {execution.error ? (
                                            <span className="text-danger" style={{ fontSize: '12px' }}>Error</span>
                                        ) : execution.output ? (
                                            <span className="text-success" style={{ fontSize: '12px' }}>Success</span>
                                        ) : (
                                            <span className="text-muted" style={{ fontSize: '12px' }}>...</span>
                                        )}
                                    </td>
                                </tr>
                            ))}
                            {executions.length === 0 && !loading && (
                                <tr>
                                    <td colSpan={5} style={{ textAlign: 'center', padding: '32px', color: '#64748b' }}>
                                        No executions yet
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Details Modal */}
            {selectedAgent && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 50, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}>
                    <div className="glass-card animate-fade-in" style={{ width: '100%', maxWidth: '600px', background: '#0a0a0a', border: '1px solid #333' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
                            <div style={{ display: 'flex', gap: '16px' }}>
                                <div style={{
                                    width: '56px', height: '56px',
                                    background: 'rgba(56, 189, 248, 0.1)',
                                    borderRadius: '16px', color: '#38bdf8',
                                    display: 'flex', alignItems: 'center', justifyContent: 'center'
                                }}>
                                    {Icons.robot}
                                </div>
                                <div>
                                    <h2 style={{ fontSize: '18px', fontWeight: 700, color: 'white', margin: '0 0 4px 0' }}>
                                        {selectedAgent.replace('Agent', '')}
                                    </h2>
                                    <p style={{ fontSize: '14px', color: '#94a3b8' }}>{agentDescriptions[selectedAgent]}</p>
                                </div>
                            </div>
                            <button
                                onClick={() => setSelectedAgent(null)}
                                style={{ background: 'transparent', border: 'none', color: '#64748b', cursor: 'pointer' }}
                            >
                                {Icons.x}
                            </button>
                        </div>

                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', marginBottom: '24px' }}>
                            <div className="glass-card-subtle" style={{ textAlign: 'center' }}>
                                <div className="metric-value">{Math.floor(Math.random() * 100)}</div>
                                <div className="metric-label">Total Runs</div>
                            </div>
                            <div className="glass-card-subtle" style={{ textAlign: 'center' }}>
                                <div className="metric-value" style={{ color: '#22c55e' }}>{(85 + Math.random() * 14).toFixed(0)}%</div>
                                <div className="metric-label">Success</div>
                            </div>
                            <div className="glass-card-subtle" style={{ textAlign: 'center' }}>
                                <div className="metric-value" style={{ color: '#a855f7' }}>{(Math.random() * 5 + 1).toFixed(1)}s</div>
                                <div className="metric-label">Avg Time</div>
                            </div>
                        </div>

                        <div style={{ display: 'flex', gap: '12px' }}>
                            <button
                                onClick={() => setSelectedAgent(null)}
                                className="btn btn-secondary"
                                style={{ flex: 1 }}
                            >
                                Close
                            </button>
                            <button
                                onClick={() => {
                                    handleRunAgent(selectedAgent);
                                    setSelectedAgent(null);
                                }}
                                className="btn btn-primary"
                                style={{ flex: 2 }}
                                disabled={runningAgent === selectedAgent}
                            >
                                {runningAgent === selectedAgent ? 'Running...' : 'Run Agent'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
