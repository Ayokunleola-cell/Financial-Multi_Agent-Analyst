"use client";

import React, { useState, useEffect } from 'react';
import { getToken } from '@/lib/api';

interface Connector {
    connector_id: string;
    connector_type: string;
    name: string;
    status: string;
    enabled: boolean;
    last_sync_at: string | null;
    created_at: string;
}

interface ConnectorType {
    name: string;
    description: string;
    directions: string[];
}

interface Pipeline {
    name: string;
    description: string;
    steps: string[];
    schedule: string | null;
}

// Icons
const Icons = {
    plus: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="12" y1="5" x2="12" y2="19" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="5" y1="12" x2="19" y2="12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trash: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="3 6 5 6 21 6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    activity: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    zap: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    play: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="5 3 19 12 5 21 5 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    link: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

// Available connector icons
const connectorIcons: Record<string, string> = {
    // Accounting
    quickbooks: "📊",
    xero: "📈",
    netsuite: "🏢",
    sage: "📗",
    // Storage
    google_drive: "📁",
    // Communication
    gmail: "📧",
    outlook: "📬",
    slack: "💬",
    teams: "👥",
    // CRM
    salesforce: "☁️",
    hubspot: "🧲",
    dynamics365: "🔷",
    // Banking
    plaid: "🏦",
    // Default
    default: "🔌",
};

// Status badge colors
const statusBadges: Record<string, string> = {
    connected: "badge-success",
    disconnected: "badge-neutral",
    syncing: "badge-info",
    error: "badge-danger",
};

export default function IntegrationsPage() {
    const [connectors, setConnectors] = useState<Connector[]>([]);
    const [connectorTypes, setConnectorTypes] = useState<Record<string, ConnectorType>>({});
    const [pipelines, setPipelines] = useState<Pipeline[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [showAddModal, setShowAddModal] = useState(false);
    const [selectedType, setSelectedType] = useState<string>("");
    const [newConnectorName, setNewConnectorName] = useState("");
    const [activeTab, setActiveTab] = useState<"connectors" | "pipelines">("connectors");

    // Fetch data
    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        setIsLoading(true);
        try {
            // Fetch connector types
            const typesRes = await fetch('/api/v1/integrations/connectors/types');
            if (typesRes.ok) {
                const typesData = await typesRes.json();
                setConnectorTypes(typesData.connectors || {});
            }

            // Fetch configured connectors
            const connectorsRes = await fetch('/api/v1/integrations/connectors');
            if (connectorsRes.ok) {
                const connectorsData = await connectorsRes.json();
                setConnectors(connectorsData.connectors || []);
            }

            // Fetch pipelines
            const pipelinesRes = await fetch('/api/v1/integrations/pipelines');
            if (pipelinesRes.ok) {
                const pipelinesData = await pipelinesRes.json();
                setPipelines(pipelinesData.pipelines || []);
            }
        } catch (error) {
            console.error('Failed to fetch integrations:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const handleAddConnector = async () => {
        if (!selectedType || !newConnectorName) return;

        try {
            const res = await fetch('/api/v1/integrations/connectors', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    connector_type: selectedType,
                    name: newConnectorName,
                    credentials: {},
                    settings: {},
                }),
            });

            if (res.ok) {
                setShowAddModal(false);
                setSelectedType("");
                setNewConnectorName("");
                fetchData();
            }
        } catch (error) {
            console.error('Failed to add connector:', error);
        }
    };

    const handleTestConnection = async (connectorId: string) => {
        try {
            const res = await fetch(`/api/v1/integrations/connectors/${connectorId}/test`, {
                method: 'POST',
            });
            const data = await res.json();
            alert(data.success ? `✅ ${data.message}` : `❌ ${data.message}`);
            fetchData();
        } catch (error) {
            console.error('Test failed:', error);
        }
    };

    const handleSync = async (connectorId: string, mode: string = 'full') => {
        try {
            const res = await fetch(`/api/v1/integrations/connectors/${connectorId}/sync`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ mode }),
            });
            const data = await res.json();
            alert(data.success ? `🔄 ${data.message}` : `❌ Failed to start sync`);
            fetchData();
        } catch (error) {
            console.error('Sync failed:', error);
        }
    };

    const handleDeleteConnector = async (connectorId: string) => {
        if (!confirm('Are you sure you want to delete this connector?')) return;

        try {
            await fetch(`/api/v1/integrations/connectors/${connectorId}`, {
                method: 'DELETE',
            });
            fetchData();
        } catch (error) {
            console.error('Delete failed:', error);
        }
    };

    const handleRunPipeline = async (pipelineName: string) => {
        try {
            const res = await fetch('/api/v1/integrations/pipelines/run', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ pipeline_name: pipelineName, context: {} }),
            });
            const data = await res.json();
            alert(data.success ? `🚀 ${data.message}` : `❌ Failed to run pipeline`);
        } catch (error) {
            console.error('Pipeline run failed:', error);
        }
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Integrations</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Connect data sources and manage pipelines</p>
                </div>
                <div>
                    <button
                        onClick={() => setShowAddModal(true)}
                        className="btn btn-primary"
                    >
                        {Icons.plus}
                        Add Connector
                    </button>
                </div>
            </div>

            {/* Tabs */}
            <div style={{ display: 'flex', gap: '4px', marginBottom: '24px', background: 'rgba(255, 255, 255, 0.03)', padding: '4px', borderRadius: '12px', width: 'fit-content' }}>
                <button
                    onClick={() => setActiveTab("connectors")}
                    className={`btn btn-sm ${activeTab === "connectors" ? 'btn-secondary' : 'btn-ghost'}`}
                    style={{ background: activeTab === "connectors" ? 'rgba(255, 255, 255, 0.1)' : 'transparent', color: activeTab === "connectors" ? 'white' : '#94a3b8' }}
                >
                    Connectors
                </button>
                <button
                    onClick={() => setActiveTab("pipelines")}
                    className={`btn btn-sm ${activeTab === "pipelines" ? 'btn-secondary' : 'btn-ghost'}`}
                    style={{ background: activeTab === "pipelines" ? 'rgba(255, 255, 255, 0.1)' : 'transparent', color: activeTab === "pipelines" ? 'white' : '#94a3b8' }}
                >
                    Pipelines
                </button>
            </div>

            {/* Connectors Tab */}
            {activeTab === "connectors" && (
                <div>
                    {/* Stats */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                        <div className="metric-card">
                            <div className="metric-label">Total Connectors</div>
                            <div className="metric-value">{connectors.length}</div>
                        </div>
                        <div className="metric-card">
                            <div className="metric-label">Connected</div>
                            <div className="metric-value" style={{ color: '#22c55e' }}>
                                {connectors.filter(c => c.status === "connected").length}
                            </div>
                        </div>
                        <div className="metric-card">
                            <div className="metric-label">Syncing</div>
                            <div className="metric-value" style={{ color: '#38bdf8' }}>
                                {connectors.filter(c => c.status === "syncing").length}
                            </div>
                        </div>
                        <div className="metric-card">
                            <div className="metric-label">Available Types</div>
                            <div className="metric-value" style={{ color: '#a855f7' }}>
                                {Object.keys(connectorTypes).length}
                            </div>
                        </div>
                    </div>

                    {/* Configured Connectors */}
                    <h2 className="section-title">Active Connectors</h2>
                    {isLoading ? (
                        <div className="card" style={{ padding: '48px', textAlign: 'center', color: '#64748b' }}>Loading connectors...</div>
                    ) : connectors.length > 0 ? (
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '24px', marginBottom: '48px' }}>
                            {connectors.map((connector) => (
                                <div
                                    key={connector.connector_id}
                                    className="card card-hover"
                                >
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                                        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                                            <div style={{ fontSize: '32px' }}>
                                                {connectorIcons[connector.connector_type] || connectorIcons.default}
                                            </div>
                                            <div>
                                                <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white', margin: 0 }}>{connector.name}</h3>
                                                <p style={{ fontSize: '13px', color: '#94a3b8', textTransform: 'capitalize' }}>{connector.connector_type}</p>
                                            </div>
                                        </div>
                                        <span className={`badge ${statusBadges[connector.status] || 'badge-neutral'}`}>
                                            {connector.status}
                                        </span>
                                    </div>

                                    {connector.last_sync_at && (
                                        <p style={{ fontSize: '12px', color: '#64748b', marginBottom: '16px' }}>
                                            Last sync: {new Date(connector.last_sync_at).toLocaleString()}
                                        </p>
                                    )}

                                    <div style={{ display: 'flex', gap: '8px' }}>
                                        <button
                                            onClick={() => handleTestConnection(connector.connector_id)}
                                            className="btn btn-secondary btn-sm"
                                            style={{ flex: 1 }}
                                        >
                                            Test
                                        </button>
                                        <button
                                            onClick={() => handleSync(connector.connector_id)}
                                            className="btn btn-secondary btn-sm"
                                            style={{ flex: 1, color: '#38bdf8', borderColor: 'rgba(56, 189, 248, 0.2)' }}
                                        >
                                            Sync
                                        </button>
                                        <button
                                            onClick={() => handleDeleteConnector(connector.connector_id)}
                                            className="btn btn-secondary btn-sm"
                                            style={{ color: '#ef4444', borderColor: 'rgba(239, 68, 68, 0.2)' }}
                                        >
                                            {Icons.trash}
                                        </button>
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="card empty-state" style={{ marginBottom: '48px' }}>
                            <div className="empty-state-icon">{Icons.link}</div>
                            <h3 className="empty-state-title">No Connectors Configured</h3>
                            <p className="empty-state-description">Add a connector to start syncing data.</p>
                            <button
                                onClick={() => setShowAddModal(true)}
                                className="btn btn-primary"
                                style={{ marginTop: '16px' }}
                            >
                                Add Your First Connector
                            </button>
                        </div>
                    )}

                    {/* Available Connector Types */}
                    <div style={{ marginBottom: '24px' }}>
                        <h2 className="section-title">Available Integrations</h2>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '16px' }}>
                            {Object.entries(connectorTypes).map(([type, info]) => (
                                <div
                                    key={type}
                                    onClick={() => {
                                        setSelectedType(type);
                                        setShowAddModal(true);
                                    }}
                                    className="card card-hover"
                                    style={{ cursor: 'pointer', textAlign: 'center', padding: '24px' }}
                                >
                                    <div style={{ fontSize: '32px', marginBottom: '12px' }}>{connectorIcons[type] || connectorIcons.default}</div>
                                    <div style={{ fontWeight: 600, color: 'white', fontSize: '14px' }}>{info.name}</div>

                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            )}

            {/* Pipelines Tab */}
            {activeTab === "pipelines" && (
                <div>
                    {pipelines.length > 0 ? (
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(350px, 1fr))', gap: '24px' }}>
                            {pipelines.map((pipeline) => (
                                <div
                                    key={pipeline.name}
                                    className="card"
                                >
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
                                        <div>
                                            <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white' }}>{pipeline.name}</h3>
                                            <p style={{ fontSize: '13px', color: '#94a3b8' }}>{pipeline.description}</p>
                                        </div>
                                        <div style={{ color: '#f59e0b' }}>{Icons.zap}</div>
                                    </div>

                                    <div style={{ marginBottom: '16px' }}>
                                        <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '8px' }}>Pipeline Steps:</div>
                                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                                            {pipeline.steps.map((step, index) => (
                                                <div key={step} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                                                    <span className="badge badge-neutral">
                                                        {step}
                                                    </span>
                                                    {index < pipeline.steps.length - 1 && (
                                                        <span style={{ color: '#64748b', fontSize: '12px' }}>→</span>
                                                    )}
                                                </div>
                                            ))}
                                        </div>
                                    </div>

                                    {pipeline.schedule && (
                                        <p style={{ fontSize: '12px', color: '#64748b', marginBottom: '16px' }}>
                                            Schedule: {pipeline.schedule}
                                        </p>
                                    )}

                                    <button
                                        onClick={() => handleRunPipeline(pipeline.name)}
                                        className="btn btn-secondary"
                                        style={{ width: '100%', justifyContent: 'center', color: '#38bdf8' }}
                                    >
                                        {Icons.play} Run Pipeline
                                    </button>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="empty-state">
                            <div className="empty-state-icon">{Icons.zap}</div>
                            <h3 className="empty-state-title">No Pipelines Available</h3>
                            <p className="empty-state-description">Pipelines will appear here when configured.</p>
                        </div>
                    )}
                </div>
            )}

            {/* Add Connector Modal */}
            {showAddModal && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}>
                    <div className="glass-card animate-fade-in" style={{ width: '100%', maxWidth: '400px', background: '#0a0a0a', border: '1px solid #333' }}>
                        <h2 style={{ fontSize: '18px', fontWeight: 700, color: 'white', marginBottom: '24px' }}>Add New Connector</h2>

                        <div style={{ marginBottom: '16px' }}>
                            <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Connector Type</label>
                            <select
                                value={selectedType}
                                onChange={(e) => setSelectedType(e.target.value)}
                                className="input"
                            >
                                <option value="">Select type...</option>
                                {Object.entries(connectorTypes).map(([type, info]) => (
                                    <option key={type} value={type}>{info.name}</option>
                                ))}
                            </select>
                        </div>

                        <div style={{ marginBottom: '24px' }}>
                            <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Display Name</label>
                            <input
                                type="text"
                                value={newConnectorName}
                                onChange={(e) => setNewConnectorName(e.target.value)}
                                placeholder="My Account Name"
                                className="input"
                            />
                        </div>

                        <div style={{ display: 'flex', gap: '12px' }}>
                            <button
                                onClick={() => setShowAddModal(false)}
                                className="btn btn-secondary"
                                style={{ flex: 1 }}
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleAddConnector}
                                disabled={!selectedType || !newConnectorName}
                                className="btn btn-primary"
                                style={{ flex: 1, opacity: (!selectedType || !newConnectorName) ? 0.5 : 1 }}
                            >
                                Add Connector
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
