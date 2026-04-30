'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { query, type QueryResult } from '@/lib/api';
import { formatDateTime } from '@/lib/utils';

// SVG Icons
const Icons = {
    plus: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 5v14M5 12h14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 6v6l4 2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    arrowLeft: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M19 12H5M12 19l-7-7 7-7" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    arrowRight: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M5 12h14M12 5l7 7-7 7" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

export default function HistoryPage() {
    const [queries, setQueries] = useState<QueryResult[]>([]);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(0);
    const pageSize = 10;

    useEffect(() => {
        loadHistory();
    }, [page]);

    const loadHistory = async () => {
        setLoading(true);
        try {
            const results = await query.history(pageSize, page * pageSize);
            setQueries(results);
        } catch (error) {
            console.error('Failed to load history:', error);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Query History</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>View your past analyses and reports</p>
                </div>
                <Link href="/dashboard/analyze" className="btn btn-primary">
                    {Icons.plus}
                    New Analysis
                </Link>
            </div>

            {/* History Table */}
            <div className="card" style={{ padding: 0 }}>
                {loading ? (
                    <div style={{ padding: '24px' }}>
                        {[1, 2, 3, 4, 5].map(i => (
                            <div key={i} className="skeleton" style={{ height: '60px', marginBottom: '12px' }}></div>
                        ))}
                    </div>
                ) : queries.length === 0 ? (
                    <div className="empty-state">
                        <div style={{ color: '#38bdf8', marginBottom: '12px' }}>{Icons.clock}</div>
                        <div style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '4px' }}>No queries yet</div>
                        <div style={{ fontSize: '13px', color: '#64748b', marginBottom: '16px' }}>Run your first analysis</div>
                        <Link href="/dashboard/analyze" className="btn btn-primary">Start Analysis</Link>
                    </div>
                ) : (
                    <>
                        <div style={{ overflowX: 'auto' }}>
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        <th>Ticker</th>
                                        <th>Query</th>
                                        <th>Status</th>
                                        <th>Time</th>
                                        <th>Date</th>
                                        <th></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {queries.map((q) => (
                                        <tr key={q.id}>
                                            <td>
                                                <span style={{ fontWeight: 600, color: 'white' }}>{q.ticker || 'N/A'}</span>
                                            </td>
                                            <td style={{ color: '#94a3b8', maxWidth: '280px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                                {q.summary?.slice(0, 50) || 'Analysis query'}...
                                            </td>
                                            <td>
                                                <span className={`badge ${q.status === 'completed' ? 'badge-success' : q.status === 'failed' ? 'badge-danger' : 'badge-warning'}`}>
                                                    {q.status}
                                                </span>
                                            </td>
                                            <td style={{ color: '#94a3b8' }}>
                                                {q.execution_time ? `${q.execution_time.toFixed(2)}s` : 'N/A'}
                                            </td>
                                            <td style={{ color: '#94a3b8', whiteSpace: 'nowrap' }}>
                                                {formatDateTime(q.created_at)}
                                            </td>
                                            <td>
                                                <Link href={`/dashboard/analyze?ticker=${q.ticker}`} className="btn btn-ghost btn-sm">
                                                    View
                                                </Link>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        {/* Pagination */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '16px 24px', borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                            <button
                                onClick={() => setPage(p => Math.max(0, p - 1))}
                                disabled={page === 0}
                                className="btn btn-secondary btn-sm"
                                style={{ opacity: page === 0 ? 0.5 : 1, display: 'flex', alignItems: 'center', gap: '6px' }}
                            >
                                {Icons.arrowLeft} Previous
                            </button>
                            <span style={{ fontSize: '13px', color: '#64748b' }}>Page {page + 1}</span>
                            <button
                                onClick={() => setPage(p => p + 1)}
                                disabled={queries.length < pageSize}
                                className="btn btn-secondary btn-sm"
                                style={{ opacity: queries.length < pageSize ? 0.5 : 1, display: 'flex', alignItems: 'center', gap: '6px' }}
                            >
                                Next {Icons.arrowRight}
                            </button>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}
