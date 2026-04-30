"use client";

import React, { useState } from 'react';

interface AuditViolation {
    id: string;
    type: string;
    severity: string;
    title: string;
    description: string;
    entity_type: string;
    entity_id: string;
    detected_at: string;
    recommended_action: string | null;
    status: string;
}

interface FraudAnomaly {
    id: string;
    indicator: string;
    risk_score: number;
    risk_level: string;
    title: string;
    description: string;
    transaction_id: string;
    amount: number;
    detected_at: string;
    investigation_required: boolean;
}

interface AuditResults {
    run_at: string;
    duration_seconds: number;
    total_violations: number;
    by_severity: Record<string, number>;
    by_type: Record<string, number>;
    violations: AuditViolation[];
    alerts_generated: number;
}

interface FraudResults {
    run_at: string;
    duration_seconds: number;
    transactions_analyzed: number;
    total_anomalies: number;
    high_risk_count: number;
    by_indicator: Record<string, number>;
    anomalies: FraudAnomaly[];
    investigations_created: number;
    total_amount_flagged: number;
}

// Color mappings
const severityBadges: Record<string, string> = {
    critical: "badge-danger",
    high: "badge-warning",
    medium: "badge-warning", // Mapping high/medium to warning for simplicity, or could add badge-orange
    low: "badge-info",
};

const riskColors: Record<string, string> = {
    critical: "#ef4444",
    high: "#f97316",
    medium: "#f59e0b",
    low: "#3b82f6",
};

// Indicator icons
const indicatorIcons: Record<string, string> = {
    benford_violation: "📊",
    statistical_outlier: "📈",
    round_amount: "🔢",
    split_transaction: "✂️",
    velocity_spike: "⚡",
    unusual_vendor: "🏢",
    unusual_timing: "⏰",
    ml_anomaly: "🤖",
    pattern_match: "🔍",
};

// Violation type icons
const violationIcons: Record<string, string> = {
    segregation_of_duties: "👥",
    approval_limit: "📋",
    missing_approval: "❌",
    duplicate_payment: "📑",
    unusual_pattern: "🔍",
    policy_violation: "📜",
    access_violation: "🔐",
    vendor_change: "🏢",
};

// Icons
const Icons = {
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    shield: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alertTriangle: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="9" x2="12" y2="13" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="17" x2="12.01" y2="17" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    checkCircle: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="22 4 12 14.01 9 11.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    search: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    x: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="6" x2="6" y2="18" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="6" y1="6" x2="18" y2="18" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

export default function AuditDashboardPage() {
    const [activeTab, setActiveTab] = useState<'audit' | 'fraud'>('audit');
    const [auditResults, setAuditResults] = useState<AuditResults | null>(null);
    const [fraudResults, setFraudResults] = useState<FraudResults | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [selectedViolation, setSelectedViolation] = useState<AuditViolation | null>(null);
    const [selectedAnomaly, setSelectedAnomaly] = useState<FraudAnomaly | null>(null);

    // Run continuous audit
    const runAudit = async () => {
        setIsLoading(true);
        try {
            const response = await fetch('/api/v1/advanced-agents/audit/run', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    include_users: true,
                    include_approvals: true,
                    include_transactions: true,
                    include_vendors: true,
                }),
            });

            if (response.ok) {
                const data = await response.json();
                setAuditResults(data);
            }
        } catch (error) {
            console.error('Audit run failed:', error);
        } finally {
            setIsLoading(false);
        }
    };

    // Run fraud detection
    const runFraudDetection = async () => {
        setIsLoading(true);
        try {
            const response = await fetch('/api/v1/advanced-agents/fraud/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    analysis_days: 30,
                    include_benford: true,
                    include_velocity: true,
                    include_patterns: true,
                }),
            });

            if (response.ok) {
                const data = await response.json();
                setFraudResults(data);
            }
        } catch (error) {
            console.error('Fraud detection failed:', error);
        } finally {
            setIsLoading(false);
        }
    };

    // Format currency
    const formatCurrency = (amount: number) => {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
        }).format(amount);
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Audit & Fraud Detection</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Continuous monitoring and anomaly detection</p>
                </div>
            </div>

            {/* Tabs */}
            <div style={{ display: 'flex', gap: '4px', marginBottom: '32px', background: 'rgba(255, 255, 255, 0.03)', padding: '4px', borderRadius: '12px', width: 'fit-content' }}>
                <button
                    onClick={() => setActiveTab('audit')}
                    className={`btn btn-sm ${activeTab === 'audit' ? 'btn-secondary' : 'btn-ghost'}`}
                    style={{ background: activeTab === 'audit' ? 'rgba(255, 255, 255, 0.1)' : 'transparent', color: activeTab === 'audit' ? 'white' : '#94a3b8' }}
                >
                    {Icons.search} Continuous Audit
                </button>
                <button
                    onClick={() => setActiveTab('fraud')}
                    className={`btn btn-sm ${activeTab === 'fraud' ? 'btn-secondary' : 'btn-ghost'}`}
                    style={{ background: activeTab === 'fraud' ? 'rgba(255, 255, 255, 0.1)' : 'transparent', color: activeTab === 'fraud' ? 'white' : '#94a3b8' }}
                >
                    {Icons.shield} Fraud Detection
                </button>
            </div>

            {/* Audit Tab */}
            {activeTab === 'audit' && (
                <div>
                    {/* Run Button */}
                    <div style={{ marginBottom: '24px' }}>
                        <button
                            onClick={runAudit}
                            disabled={isLoading}
                            className="btn btn-primary"
                        >
                            {isLoading ? <span className="animate-spin">{Icons.refresh}</span> : Icons.search}
                            {isLoading ? "Running Audit..." : "Run Continuous Audit"}
                        </button>
                    </div>

                    {/* Results */}
                    {auditResults ? (
                        <>
                            {/* Summary Cards */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                                <div className="metric-card">
                                    <div className="metric-label">Total Violations</div>
                                    <div className="metric-value">{auditResults.total_violations}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label" style={{ color: '#ef4444' }}>Critical</div>
                                    <div className="metric-value" style={{ color: '#ef4444' }}>{auditResults.by_severity.critical || 0}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label" style={{ color: '#fbbf24' }}>High Priority</div>
                                    <div className="metric-value" style={{ color: '#fbbf24' }}>{auditResults.by_severity.high || 0}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label" style={{ color: '#38bdf8' }}>Alerts Generated</div>
                                    <div className="metric-value" style={{ color: '#38bdf8' }}>{auditResults.alerts_generated}</div>
                                </div>
                            </div>

                            {/* Violations List */}
                            <div className="card">
                                <h3 className="section-title" style={{ marginBottom: '16px' }}>Violations</h3>

                                {auditResults.violations.length > 0 ? (
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        {auditResults.violations.map((violation) => (
                                            <div
                                                key={violation.id}
                                                onClick={() => setSelectedViolation(violation)}
                                                className="card card-hover"
                                                style={{ padding: '16px', cursor: 'pointer', background: 'rgba(255,255,255,0.03)' }}
                                            >
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                                        <span style={{ fontSize: '16px' }}>{violationIcons[violation.type] || "⚠️"}</span>
                                                        <span style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{violation.title}</span>
                                                    </div>
                                                    <span className={`badge ${severityBadges[violation.severity] || 'badge-neutral'}`} style={{ fontSize: '10px' }}>
                                                        {violation.severity}
                                                    </span>
                                                </div>
                                                <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5', marginBottom: '12px' }}>{violation.description}</p>
                                                <div style={{ display: 'flex', gap: '16px', fontSize: '11px', color: '#64748b' }}>
                                                    <span>Entity: <span style={{ color: '#cbd5e1' }}>{violation.entity_type}</span></span>
                                                    <span>ID: <span style={{ color: '#cbd5e1' }}>{violation.entity_id}</span></span>
                                                    <span>{new Date(violation.detected_at).toLocaleString()}</span>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <div className="empty-state" style={{ padding: '64px 0' }}>
                                        <div className="empty-state-icon" style={{ color: '#22c55e' }}>{Icons.checkCircle}</div>
                                        <p className="empty-state-description">No violations detected. All systems compliant.</p>
                                    </div>
                                )}
                            </div>
                        </>
                    ) : (
                        <div className="empty-state">
                            <div className="empty-state-icon">{Icons.search}</div>
                            <h3 className="empty-state-title">Continuous Audit</h3>
                            <p className="empty-state-description">Run the audit to check for control violations</p>
                            <ul style={{ textAlign: 'left', display: 'inline-block', marginTop: '16px', color: '#94a3b8', fontSize: '13px' }}>
                                <li style={{ marginBottom: '8px' }}>• Segregation of duties testing</li>
                                <li style={{ marginBottom: '8px' }}>• Approval limit compliance</li>
                                <li style={{ marginBottom: '8px' }}>• Duplicate payment detection</li>
                                <li>• Vendor master file monitoring</li>
                            </ul>
                        </div>
                    )}
                </div>
            )}

            {/* Fraud Tab */}
            {activeTab === 'fraud' && (
                <div>
                    {/* Run Button */}
                    <div style={{ marginBottom: '24px' }}>
                        <button
                            onClick={runFraudDetection}
                            disabled={isLoading}
                            className="btn btn-primary"
                        >
                            {isLoading ? <span className="animate-spin">{Icons.refresh}</span> : Icons.shield}
                            {isLoading ? "Analyzing..." : "Run Fraud Detection"}
                        </button>
                    </div>

                    {/* Results */}
                    {fraudResults ? (
                        <>
                            {/* Summary Cards */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                                <div className="metric-card">
                                    <div className="metric-label">Transactions Analyzed</div>
                                    <div className="metric-value">{fraudResults.transactions_analyzed}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label" style={{ color: '#ef4444' }}>Total Anomalies</div>
                                    <div className="metric-value" style={{ color: '#ef4444' }}>{fraudResults.total_anomalies}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label" style={{ color: '#ef4444' }}>High Risk</div>
                                    <div className="metric-value" style={{ color: '#ef4444' }}>{fraudResults.high_risk_count}</div>
                                </div>
                                <div className="metric-card">
                                    <div className="metric-label" style={{ color: '#fbbf24' }}>Amount Flagged</div>
                                    <div className="metric-value" style={{ color: '#fbbf24' }}>{formatCurrency(fraudResults.total_amount_flagged)}</div>
                                </div>
                            </div>

                            {/* By Indicator */}
                            {Object.keys(fraudResults.by_indicator).length > 0 && (
                                <div className="card" style={{ marginBottom: '24px' }}>
                                    <h3 className="section-title" style={{ marginBottom: '16px' }}>Anomalies by Indicator</h3>
                                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                                        {Object.entries(fraudResults.by_indicator).map(([indicator, count]) => (
                                            <div key={indicator} className="badge badge-neutral" style={{ padding: '8px 12px', fontSize: '12px' }}>
                                                <span style={{ marginRight: '6px' }}>{indicatorIcons[indicator] || "🔍"}</span>
                                                <span style={{ color: '#cbd5e1' }}>{indicator.replace(/_/g, ' ')}</span>
                                                <span style={{ marginLeft: '8px', fontWeight: 700, color: 'white' }}>{count}</span>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* Anomalies List */}
                            <div className="card">
                                <h3 className="section-title" style={{ marginBottom: '16px' }}>Detected Anomalies</h3>

                                {fraudResults.anomalies.length > 0 ? (
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        {fraudResults.anomalies.map((anomaly) => (
                                            <div
                                                key={anomaly.id}
                                                onClick={() => setSelectedAnomaly(anomaly)}
                                                className="card card-hover"
                                                style={{
                                                    padding: '16px',
                                                    cursor: 'pointer',
                                                    background: 'rgba(255,255,255,0.03)',
                                                    borderLeft: `4px solid ${riskColors[anomaly.risk_level]}`
                                                }}
                                            >
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                                        <span style={{ fontSize: '16px' }}>{indicatorIcons[anomaly.indicator] || "🔍"}</span>
                                                        <span style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{anomaly.title}</span>
                                                        {anomaly.investigation_required && (
                                                            <span className="badge badge-danger" style={{ fontSize: '10px' }}>
                                                                Investigation Required
                                                            </span>
                                                        )}
                                                    </div>
                                                    <span style={{ fontSize: '13px', fontWeight: 700, color: 'white' }}>
                                                        {formatCurrency(anomaly.amount)}
                                                    </span>
                                                </div>
                                                <p style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.5', marginBottom: '12px' }}>{anomaly.description}</p>

                                                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                                                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1 }}>
                                                        <span style={{ fontSize: '11px', color: '#64748b' }}>Risk Score:</span>
                                                        <div style={{ height: '6px', background: 'rgba(255,255,255,0.1)', flex: 1, maxWidth: '100px', borderRadius: '3px' }}>
                                                            <div
                                                                style={{
                                                                    height: '100%',
                                                                    width: `${anomaly.risk_score * 100}%`,
                                                                    background: riskColors[anomaly.risk_level],
                                                                    borderRadius: '3px'
                                                                }}
                                                            />
                                                        </div>
                                                        <span style={{ fontSize: '11px', fontWeight: 600, color: 'white' }}>{(anomaly.risk_score * 100).toFixed(0)}%</span>
                                                    </div>
                                                    <span style={{ fontSize: '11px', color: '#64748b' }}>Tx: {anomaly.transaction_id}</span>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <div className="empty-state" style={{ padding: '64px 0' }}>
                                        <div className="empty-state-icon" style={{ color: '#22c55e' }}>{Icons.checkCircle}</div>
                                        <p className="empty-state-description">No anomalies detected. Transactions appear normal.</p>
                                    </div>
                                )}
                            </div>
                        </>
                    ) : (
                        <div className="empty-state">
                            <div className="empty-state-icon">{Icons.shield}</div>
                            <h3 className="empty-state-title">Fraud Detection</h3>
                            <p className="empty-state-description">Analyze transactions for potential fraud</p>
                            <ul style={{ textAlign: 'left', display: 'inline-block', marginTop: '16px', color: '#94a3b8', fontSize: '13px' }}>
                                <li style={{ marginBottom: '8px' }}>• Benford's Law analysis</li>
                                <li style={{ marginBottom: '8px' }}>• Statistical outlier detection</li>
                                <li style={{ marginBottom: '8px' }}>• Transaction splitting detection</li>
                                <li>• Velocity monitoring</li>
                            </ul>
                        </div>
                    )}
                </div>
            )}

            {/* Violation Detail Modal */}
            {selectedViolation && (
                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                    <div className="card" style={{ maxWidth: '600px', width: '100%', maxHeight: '90vh', overflowY: 'auto' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                            <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', margin: 0 }}>{selectedViolation.title}</h3>
                            <button
                                onClick={() => setSelectedViolation(null)}
                                className="btn btn-ghost"
                                style={{ padding: '8px', color: '#94a3b8' }}
                            >
                                {Icons.x}
                            </button>
                        </div>

                        <div style={{ display: 'flex', gap: '8px', marginBottom: '24px' }}>
                            <span className={`badge ${severityBadges[selectedViolation.severity]}`}>
                                {selectedViolation.severity}
                            </span>
                            <span className="badge badge-neutral">
                                {selectedViolation.type.replace(/_/g, ' ')}
                            </span>
                        </div>

                        <div style={{ marginBottom: '24px' }}>
                            <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '8px' }}>Description</h4>
                            <p style={{ color: '#cbd5e1', lineHeight: '1.6' }}>{selectedViolation.description}</p>
                        </div>

                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px', marginBottom: '24px' }}>
                            <div>
                                <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>Entity Type</h4>
                                <div style={{ color: 'white' }}>{selectedViolation.entity_type}</div>
                            </div>
                            <div>
                                <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>Entity ID</h4>
                                <div style={{ color: 'white' }}>{selectedViolation.entity_id}</div>
                            </div>
                            <div>
                                <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>Status</h4>
                                <div style={{ color: 'white' }}>{selectedViolation.status}</div>
                            </div>
                            <div>
                                <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>Detected</h4>
                                <div style={{ color: 'white' }}>{new Date(selectedViolation.detected_at).toLocaleString()}</div>
                            </div>
                        </div>

                        {selectedViolation.recommended_action && (
                            <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.2)', padding: '16px', borderRadius: '12px' }}>
                                <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginBottom: '6px' }}>Recommended Action</h4>
                                <p style={{ fontSize: '13px', color: '#cbd5e1', margin: 0 }}>{selectedViolation.recommended_action}</p>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Anomaly Detail Modal */}
            {selectedAnomaly && (
                <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                    <div className="card" style={{ maxWidth: '600px', width: '100%', maxHeight: '90vh', overflowY: 'auto' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                            <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', margin: 0 }}>{selectedAnomaly.title}</h3>
                            <button
                                onClick={() => setSelectedAnomaly(null)}
                                className="btn btn-ghost"
                                style={{ padding: '8px', color: '#94a3b8' }}
                            >
                                {Icons.x}
                            </button>
                        </div>

                        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                <div style={{ display: 'flex', gap: '8px' }}>
                                    <span className={`badge ${selectedAnomaly.risk_level === 'high' || selectedAnomaly.risk_level === 'critical' ? 'badge-danger' : 'badge-warning'}`}>
                                        {selectedAnomaly.risk_level} risk
                                    </span>
                                    <span className="badge badge-neutral">
                                        {indicatorIcons[selectedAnomaly.indicator]} {selectedAnomaly.indicator.replace(/_/g, ' ')}
                                    </span>
                                </div>
                                <div style={{ fontSize: '24px', fontWeight: 700, color: 'white' }}>
                                    {formatCurrency(selectedAnomaly.amount)}
                                </div>
                            </div>

                            <div>
                                <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '8px' }}>Description</h4>
                                <p style={{ color: '#cbd5e1', lineHeight: '1.6' }}>{selectedAnomaly.description}</p>
                            </div>

                            <div>
                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px', fontSize: '13px' }}>
                                    <span style={{ color: '#94a3b8' }}>Risk Score</span>
                                    <span style={{ fontWeight: 700, color: 'white' }}>{(selectedAnomaly.risk_score * 100).toFixed(0)}%</span>
                                </div>
                                <div style={{ height: '8px', background: 'rgba(255,255,255,0.1)', borderRadius: '4px', overflow: 'hidden' }}>
                                    <div
                                        style={{
                                            height: '100%',
                                            width: `${selectedAnomaly.risk_score * 100}%`,
                                            background: riskColors[selectedAnomaly.risk_level],
                                            borderRadius: '4px'
                                        }}
                                    />
                                </div>
                            </div>

                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
                                <div>
                                    <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>Transaction ID</h4>
                                    <div style={{ color: 'white', fontFamily: 'monospace' }}>{selectedAnomaly.transaction_id}</div>
                                </div>
                                <div>
                                    <h4 style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>Detected</h4>
                                    <div style={{ color: 'white' }}>{new Date(selectedAnomaly.detected_at).toLocaleString()}</div>
                                </div>
                            </div>

                            {selectedAnomaly.investigation_required && (
                                <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', padding: '16px', borderRadius: '12px' }}>
                                    <h4 style={{ fontSize: '13px', fontWeight: 600, color: '#ef4444', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                                        {Icons.alertTriangle} Investigation Required
                                    </h4>
                                    <p style={{ fontSize: '13px', color: '#cbd5e1', margin: 0 }}>
                                        This anomaly has a high risk score and requires immediate investigation.
                                    </p>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
