'use client';

import { useState, useEffect } from 'react';
import { getToken } from '@/lib/api';

// Icons
const Icons = {
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    x: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="18" y1="6" x2="6" y2="18" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="6" y1="6" x2="18" y2="18" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="12 6 12 12 16 14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alertCircle: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="8" x2="12" y2="12" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="16" x2="12.01" y2="16" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    fileText: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="14 2 14 8 20 8" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="16" y1="13" x2="8" y2="13" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="16" y1="17" x2="8" y2="17" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="10 9 9 9 8 9" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    filter: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

interface ReviewItem {
    id: number;
    source_type: string;
    source_id: number;
    review_type: string;
    priority: number;
    reason: string | null;
    ai_suggestion: string | null;
    confidence_score: number;
    status: string;
    assigned_to: number | null;
    extracted_data: Record<string, unknown> | null;
    original_data: Record<string, unknown> | null;
    created_at: string;
    completed_at: string | null;
}

interface ReviewStats {
    total_pending: number;
    by_type: Record<string, number>;
    by_priority: Record<string, number>;
    oldest_item_age_hours: number | null;
    average_resolution_hours: number | null;
}

const priorityLabels: Record<number, string> = {
    1: 'Low',
    2: 'Normal',
    3: 'High',
    4: 'Urgent',
    5: 'Critical',
};

const priorityBadges: Record<number, string> = {
    1: 'badge-neutral',
    2: 'badge-info',
    3: 'badge-warning',
    4: 'badge-danger',
    5: 'badge-danger', // Critical same as urgent for now
};

export default function ReviewQueuePage() {
    const [items, setItems] = useState<ReviewItem[]>([]);
    const [stats, setStats] = useState<ReviewStats | null>(null);
    const [loading, setLoading] = useState(true);
    const [selectedItem, setSelectedItem] = useState<ReviewItem | null>(null);
    const [filter, setFilter] = useState({
        status: 'pending',
        type: '',
        assignedToMe: false,
    });
    const [actionModal, setActionModal] = useState<{
        isOpen: boolean;
        action: string;
        itemId: number | null;
    }>({ isOpen: false, action: '', itemId: null });
    const [actionNotes, setActionNotes] = useState('');
    const [processing, setProcessing] = useState(false);

    useEffect(() => {
        fetchReviewItems();
        fetchStats();
    }, [filter]);

    const fetchReviewItems = async () => {
        setLoading(true);
        try {
            const token = getToken();
            if (!token) return;

            const params = new URLSearchParams();
            if (filter.status) params.append('status_filter', filter.status);
            if (filter.type) params.append('source_type', filter.type);
            if (filter.assignedToMe) params.append('assigned_to_me', 'true');

            const response = await fetch(`/api/v1/review?${params}`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setItems(data);
            }
        } catch (error) {
            console.error('Failed to fetch review items:', error);
        } finally {
            setLoading(false);
        }
    };

    const fetchStats = async () => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/review/stats`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setStats(data);
            }
        } catch (error) {
            console.error('Failed to fetch stats:', error);
        }
    };

    const handleAction = async (action: string, itemId: number) => {
        setProcessing(true);
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/review/${itemId}/action`, {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    action,
                    notes: actionNotes || null,
                }),
            });

            if (response.ok) {
                await fetchReviewItems();
                await fetchStats();
                setActionModal({ isOpen: false, action: '', itemId: null });
                setActionNotes('');
                setSelectedItem(null);
            }
        } catch (error) {
            console.error('Action failed:', error);
        } finally {
            setProcessing(false);
        }
    };

    const formatDate = (dateString: string) => {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
        });
    };

    const getTimeAgo = (dateString: string) => {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now.getTime() - date.getTime();
        const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
        const diffDays = Math.floor(diffHours / 24);

        if (diffDays > 0) return `${diffDays}d ago`;
        if (diffHours > 0) return `${diffHours}h ago`;
        return 'Just now';
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Review Queue</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Human verification for agent tasks</p>
                </div>
                <div style={{ display: 'flex', gap: '12px' }}>
                    <select
                        value={filter.status}
                        onChange={(e) => setFilter({ ...filter, status: e.target.value })}
                        className="input"
                        style={{ width: 'auto', fontSize: '12px', padding: '8px 12px' }}
                    >
                        <option value="pending">Pending</option>
                        <option value="approved">Approved</option>
                        <option value="rejected">Rejected</option>
                        <option value="">All Statuses</option>
                    </select>
                    <button onClick={() => { fetchReviewItems(); fetchStats(); }} className="btn btn-secondary btn-sm">
                        {Icons.refresh}
                        Refresh
                    </button>
                </div>
            </div>

            {/* Stats Grid */}
            {stats && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Pending Reviews</div>
                            <div style={{ color: '#f59e0b' }}>{Icons.clock}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#f59e0b' }}>{stats.total_pending}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Items awaiting action</div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Oldest Pending</div>
                            <div style={{ color: '#38bdf8' }}>{Icons.alertCircle}</div>
                        </div>
                        <div className="metric-value">
                            {stats.oldest_item_age_hours ? `${Math.round(stats.oldest_item_age_hours)}h` : '-'}
                        </div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Wait time</div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Avg Resolution</div>
                            <div style={{ color: '#22c55e' }}>{Icons.check}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#22c55e' }}>
                            {stats.average_resolution_hours ? `${Math.round(stats.average_resolution_hours)}h` : '-'}
                        </div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Turnaround time</div>
                    </div>
                </div>
            )}

            {/* Main Content Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '24px' }}>

                {/* List View */}
                <div style={{ gridColumn: 'span 12' }} className="lg:col-span-8">
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
                        <h2 className="section-title">Items</h2>
                        <div style={{ display: 'flex', gap: '8px' }}>
                            <select
                                value={filter.type}
                                onChange={(e) => setFilter({ ...filter, type: e.target.value })}
                                className="input"
                                style={{ width: 'auto', fontSize: '12px', padding: '6px 12px' }}
                            >
                                <option value="">All Types</option>
                                <option value="invoice">Invoices</option>
                                <option value="expense">Expenses</option>
                                <option value="document">Documents</option>
                            </select>
                            <label className="btn btn-secondary btn-sm" style={{ fontWeight: 400 }}>
                                <input
                                    type="checkbox"
                                    checked={filter.assignedToMe}
                                    onChange={(e) => setFilter({ ...filter, assignedToMe: e.target.checked })}
                                    style={{ marginRight: '8px' }}
                                />
                                My Items
                            </label>
                        </div>
                    </div>

                    {loading ? (
                        <div className="card" style={{ padding: '48px', textAlign: 'center', color: '#64748b' }}>Loading items...</div>
                    ) : items.length === 0 ? (
                        <div className="card empty-state">
                            <div className="empty-state-icon">{Icons.check}</div>
                            <h3 className="empty-state-title">All caught up!</h3>
                            <p className="empty-state-description">No items pending review matching your filters.</p>
                        </div>
                    ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                            {items.map((item) => (
                                <div
                                    key={item.id}
                                    onClick={() => setSelectedItem(item)}
                                    className={`card card-hover ${selectedItem?.id === item.id ? 'border-primary' : ''}`}
                                    style={{
                                        cursor: 'pointer',
                                        borderLeft: selectedItem?.id === item.id ? '4px solid #38bdf8' : '1px solid var(--color-border)'
                                    }}
                                >
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                                        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                                            <div style={{
                                                width: '40px', height: '40px',
                                                background: 'rgba(255, 255, 255, 0.05)',
                                                borderRadius: '10px', color: '#94a3b8',
                                                display: 'flex', alignItems: 'center', justifyContent: 'center'
                                            }}>
                                                {Icons.fileText}
                                            </div>
                                            <div>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                                    <span style={{ fontSize: '14px', fontWeight: 600, color: 'white', textTransform: 'capitalize' }}>
                                                        {item.source_type}
                                                    </span>
                                                    <span style={{ fontSize: '12px', color: '#64748b' }}>#{item.source_id}</span>
                                                </div>
                                                <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                                                    {getTimeAgo(item.created_at)} • Confidence: <span style={{ color: item.confidence_score > 0.8 ? '#22c55e' : '#f59e0b' }}>{(item.confidence_score * 100).toFixed(0)}%</span>
                                                </div>
                                            </div>
                                        </div>
                                        <span className={`badge ${priorityBadges[item.priority] || 'badge-neutral'}`}>
                                            {priorityLabels[item.priority]}
                                        </span>
                                    </div>

                                    {item.reason && (
                                        <div style={{ fontSize: '13px', color: '#94a3b8', background: 'rgba(0,0,0,0.2)', padding: '8px 12px', borderRadius: '8px', marginTop: '8px' }}>
                                            <span style={{ color: '#f59e0b', fontWeight: 500 }}>Review Reason:</span> {item.reason}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Info Panel - 4 columns on large screens */}
                <div style={{ gridColumn: 'span 12' }} className="lg:col-span-4">
                    <div className="card" style={{ position: 'sticky', top: '24px' }}>
                        {selectedItem ? (
                            <>
                                <div style={{ paddingBottom: '16px', borderBottom: '1px solid var(--color-border)', marginBottom: '16px' }}>
                                    <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'white' }}>Item Details</h3>
                                </div>

                                {/* AI Suggestion */}
                                {selectedItem.ai_suggestion && (
                                    <div style={{ marginBottom: '24px' }}>
                                        <p className="text-xs text-info uppercase tracking-wider mb-2" style={{ fontWeight: 600 }}>AI Suggestion</p>
                                        <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.2)', padding: '12px', borderRadius: '8px', fontSize: '13px', color: '#e0f2fe' }}>
                                            {selectedItem.ai_suggestion}
                                        </div>
                                    </div>
                                )}

                                {/* Data Block */}
                                {selectedItem.extracted_data && (
                                    <div style={{ marginBottom: '24px' }}>
                                        <p className="text-xs text-muted uppercase tracking-wider mb-2" style={{ fontWeight: 600 }}>Data Points</p>
                                        <div className="scrollable" style={{ maxHeight: '200px', background: '#000', borderRadius: '8px', padding: '12px' }}>
                                            <pre style={{ fontSize: '11px', color: '#cbd5e1', fontFamily: 'monospace' }}>
                                                {JSON.stringify(selectedItem.extracted_data, null, 2)}
                                            </pre>
                                        </div>
                                    </div>
                                )}

                                {/* Actions */}
                                {selectedItem.status === 'pending' && (
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                                            <button
                                                onClick={() => setActionModal({ isOpen: true, action: 'approve', itemId: selectedItem.id })}
                                                className="btn"
                                                style={{ background: 'rgba(34, 197, 94, 0.15)', color: '#22c55e', border: '1px solid rgba(34, 197, 94, 0.3)' }}
                                            >
                                                Approve
                                            </button>
                                            <button
                                                onClick={() => setActionModal({ isOpen: true, action: 'reject', itemId: selectedItem.id })}
                                                className="btn"
                                                style={{ background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444', border: '1px solid rgba(239, 68, 68, 0.3)' }}
                                            >
                                                Reject
                                            </button>
                                        </div>
                                        <button
                                            onClick={() => setActionModal({ isOpen: true, action: 'request_info', itemId: selectedItem.id })}
                                            className="btn btn-secondary"
                                            style={{ width: '100%' }}
                                        >
                                            Request Information
                                        </button>
                                    </div>
                                )}
                            </>
                        ) : (
                            <div className="empty-state" style={{ padding: '64px 24px' }}>
                                <div className="empty-state-icon">{Icons.fileText}</div>
                                <p className="empty-state-description">Select an item from the list to view details and take action.</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* Modal */}
            {actionModal.isOpen && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}>
                    <div className="glass-card animate-fade-in" style={{ width: '100%', maxWidth: '400px', background: '#0a0a0a', border: '1px solid #333' }}>
                        <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', marginBottom: '16px', textTransform: 'capitalize' }}>
                            {actionModal.action.replace('_', ' ')} Item
                        </h3>
                        <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
                            Are you sure you want to {actionModal.action.replace('_', ' ')} this item? You can add optional notes below.
                        </p>

                        <textarea
                            value={actionNotes}
                            onChange={(e) => setActionNotes(e.target.value)}
                            className="input"
                            rows={3}
                            placeholder="Add notes..."
                            style={{ width: '100%', marginBottom: '24px', resize: 'none' }}
                        />

                        <div style={{ display: 'flex', gap: '12px' }}>
                            <button
                                onClick={() => setActionModal({ isOpen: false, action: '', itemId: null })}
                                className="btn btn-secondary"
                                style={{ flex: 1 }}
                            >
                                Cancel
                            </button>
                            <button
                                onClick={() => actionModal.itemId && handleAction(actionModal.action, actionModal.itemId)}
                                className={`btn ${actionModal.action === 'approve' ? 'btn-primary' :
                                    actionModal.action === 'reject' ? 'btn-secondary' : 'btn-secondary'
                                    }`}
                                style={actionModal.action === 'reject' ? { borderColor: '#ef4444', color: '#ef4444' } : { flex: 1 }}
                                disabled={processing}
                            >
                                {processing ? 'Processing...' : 'Confirm'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
