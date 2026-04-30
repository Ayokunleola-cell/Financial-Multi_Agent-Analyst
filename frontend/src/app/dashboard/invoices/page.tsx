'use client';

import { useState, useEffect, useRef } from 'react';
import { getToken } from '@/lib/api';
import { useSocket } from '@/components/providers/SocketProvider';

// Icons
const Icons = {
    plus: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="12" y1="5" x2="12" y2="19" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="5" y1="12" x2="19" y2="12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    search: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    filter: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    fileText: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="14 2 14 8 20 8" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="16" y1="13" x2="8" y2="13" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="16" y1="17" x2="8" y2="17" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="10 9 9 9 8 9" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    dollarSign: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <line x1="12" y1="1" x2="12" y2="23" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="12 6 12 12 16 14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alertCircle: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="8" x2="12" y2="12" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="16" x2="12.01" y2="16" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    eye: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="12" r="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    edit: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" strokeLinecap="round" strokeLinejoin="round" />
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

interface Invoice {
    id: number;
    invoice_number: string;
    vendor_id: number | null;
    vendor_name: string | null;
    invoice_date: string;
    due_date: string | null;
    subtotal: number;
    tax_amount: number;
    total_amount: number;
    currency: string;
    status: string;
    payment_terms: string | null;
    po_number: string | null;
    paid_amount: number;
    balance_due: number;
    line_items: Array<{ description: string; quantity: number; unit_price: number; amount: number }>;
    created_at: string;
    updated_at: string | null;
}

interface InvoiceSummary {
    total_invoices: number;
    total_amount: number;
    total_paid: number;
    total_outstanding: number;
    overdue_count: number;
    overdue_amount: number;
}

const statusBadges: Record<string, string> = {
    draft: 'badge-neutral',
    pending: 'badge-warning',
    approved: 'badge-info',
    rejected: 'badge-danger',
    paid: 'badge-success',
    partially_paid: 'badge-info', // Or a custom one if needed
    overdue: 'badge-danger',
};

export default function InvoicesPage() {
    const [invoices, setInvoices] = useState<Invoice[]>([]);
    const [summary, setSummary] = useState<InvoiceSummary | null>(null);
    const [loading, setLoading] = useState(true);
    const [filter, setFilter] = useState({
        status: '',
        search: '',
        overdue: false,
    });
    const [pagination, setPagination] = useState({
        page: 1,
        pageSize: 20,
        total: 0,
    });
    const [showCreateModal, setShowCreateModal] = useState(false);

    // Upload State
    const { socket } = useSocket();
    const fileInputRef = useRef<HTMLInputElement>(null);
    const logEndRef = useRef<HTMLDivElement>(null);
    const [isUploading, setIsUploading] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [processingLogs, setProcessingLogs] = useState<string[]>([]);

    useEffect(() => {
        if (!socket) return;

        const handleProgress = (data: any) => {
            if (data.agent === 'InvoiceProcessingAgent') {
                setUploadProgress(data.progress);
                setProcessingLogs(prev => [...prev, data.message]);

                // Auto scroll to bottom
                if (logEndRef.current) {
                    logEndRef.current.scrollIntoView({ behavior: 'smooth' });
                }

                if (data.step === 'complete') {
                    setTimeout(() => {
                        setIsUploading(false);
                        setProcessingLogs([]);
                        setUploadProgress(0);
                        fetchInvoices();
                        fetchSummary();
                    }, 1500);
                }
            }
        };

        socket.on('agent_progress', handleProgress);

        return () => {
            socket.off('agent_progress', handleProgress);
        };
    }, [socket]);

    const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setIsUploading(true);
        setUploadProgress(5);
        setProcessingLogs(['Uploading document...']);

        const formData = new FormData();
        formData.append('file', file);
        formData.append('organization_id', '1');

        try {
            const token = getToken();
            setProcessingLogs(prev => [...prev, 'Sending to processing agent...']);
            setUploadProgress(15);

            const response = await fetch('/api/v1/invoices/process', {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                },
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: 'Upload failed' }));
                throw new Error(errorData.detail || 'Upload failed');
            }

            const result = await response.json();
            setUploadProgress(90);
            setProcessingLogs(prev => [...prev, 'Invoice processed successfully!']);

            // Show result info
            if (result.invoice_data) {
                const data = result.invoice_data;
                setProcessingLogs(prev => [
                    ...prev,
                    `Invoice: ${data.invoice_number || 'N/A'}`,
                    `Vendor: ${data.vendor_name || 'Unknown'}`,
                    `Amount: $${data.total_amount || 0}`,
                    `Status: ${data.approval_status || 'pending'}`,
                ]);
            }

            setUploadProgress(100);
            setProcessingLogs(prev => [...prev, 'Done! Refreshing invoice list...']);

            // Refresh the invoice list and summary
            setTimeout(async () => {
                await fetchInvoices();
                await fetchSummary();
                setIsUploading(false);
                setProcessingLogs([]);
                setUploadProgress(0);
            }, 1500);

        } catch (error: any) {
            console.error('Upload error:', error);
            setProcessingLogs(prev => [...prev, `Error: ${error.message}`]);
            setTimeout(() => {
                setIsUploading(false);
                setProcessingLogs([]);
                setUploadProgress(0);
            }, 2000);
        } finally {
            if (fileInputRef.current) {
                fileInputRef.current.value = '';
            }
        }
    };

    useEffect(() => {
        fetchInvoices();
        fetchSummary();
    }, [filter, pagination.page]);

    const fetchInvoices = async () => {
        setLoading(true);
        try {
            const token = getToken();
            if (!token) return;

            const params = new URLSearchParams();
            params.append('page', pagination.page.toString());
            params.append('page_size', pagination.pageSize.toString());
            if (filter.status) params.append('status', filter.status);
            if (filter.search) params.append('search', filter.search);
            if (filter.overdue) params.append('overdue_only', 'true');

            const response = await fetch(`/api/v1/invoices?${params}`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setInvoices(data.items);
                setPagination(prev => ({ ...prev, total: data.total }));
            }
        } catch (error) {
            console.error('Failed to fetch invoices:', error);
        } finally {
            setLoading(false);
        }
    };

    const fetchSummary = async () => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/invoices/summary`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setSummary(data);
            }
        } catch (error) {
            console.error('Failed to fetch summary:', error);
        }
    };

    const formatCurrency = (amount: number, currency: string = 'USD') => {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency,
        }).format(amount);
    };

    const formatDate = (dateString: string) => {
        return new Date(dateString).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
        });
    };

    const isOverdue = (invoice: Invoice) => {
        if (!invoice.due_date) return false;
        if (['paid', 'rejected', 'cancelled'].includes(invoice.status)) return false;
        return new Date(invoice.due_date) < new Date();
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Invoices</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Track and manage vendor payments</p>
                </div>
                <div style={{ display: 'flex', gap: '12px' }}>
                    <input
                        type="file"
                        ref={fileInputRef}
                        style={{ display: 'none' }}
                        accept=".pdf,.png,.jpg,.jpeg"
                        onChange={handleFileUpload}
                    />
                    <button
                        onClick={() => fileInputRef.current?.click()}
                        disabled={isUploading}
                        className="btn btn-primary"
                        style={{ background: '#3b82f6', borderColor: '#3b82f6' }}
                    >
                        {isUploading ? <span className="animate-spin">{Icons.refresh}</span> : Icons.fileText}
                        Upload Invoice
                    </button>

                    <button onClick={() => { fetchInvoices(); fetchSummary(); }} className="btn btn-secondary btn-sm">
                        {Icons.refresh}
                        Refresh
                    </button>
                    <button
                        onClick={() => setShowCreateModal(true)}
                        className="btn btn-secondary"
                    >
                        {Icons.plus}
                        Manual Entry
                    </button>
                </div>
            </div>

            {/* Upload Progress Modal */}
            {isUploading && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(4px)' }}>
                    <div className="glass-card animate-scale-in" style={{ width: '100%', maxWidth: '420px', background: '#0f172a', border: '1px solid #334155', borderRadius: '12px', padding: '24px' }}>
                        <div style={{ textAlign: 'center', marginBottom: '24px' }}>
                            <div className="animate-pulse" style={{ width: '48px', height: '48px', background: '#3b82f6', borderRadius: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px', color: 'white' }}>
                                {Icons.fileText}
                            </div>
                            <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', marginBottom: '4px' }}>Processing Invoice</h3>
                            <p style={{ fontSize: '13px', color: '#94a3b8' }}>AI Agent is analyzing your document...</p>
                        </div>

                        {/* Progress Bar */}
                        <div style={{ height: '6px', background: '#1e293b', borderRadius: '3px', overflow: 'hidden', marginBottom: '20px' }}>
                            <div
                                style={{
                                    height: '100%',
                                    width: `${uploadProgress}%`,
                                    background: '#3b82f6',
                                    borderRadius: '3px',
                                    transition: 'width 0.5s ease-out'
                                }}
                            />
                        </div>

                        {/* Recent Log */}
                        <div style={{ background: '#020617', borderRadius: '8px', padding: '12px', height: '120px', overflowY: 'auto', border: '1px solid #1e293b', fontSize: '12px', fontFamily: 'monospace', color: '#cbd5e1' }}>
                            {processingLogs.length === 0 ? (
                                <span style={{ color: '#64748b' }}>Waiting for agent...</span>
                            ) : (
                                processingLogs.map((log, i) => (
                                    <div key={i} style={{ marginBottom: '4px', display: 'flex', gap: '8px' }}>
                                        <span style={{ color: '#3b82f6' }}>&gt;</span>
                                        <span>{log}</span>
                                    </div>
                                ))
                            )}
                            <div ref={logEndRef} />
                        </div>
                    </div>
                </div>
            )}

            {/* Metrics Grid */}
            {summary && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Total Invoices</div>
                            <div style={{ color: '#38bdf8' }}>{Icons.fileText}</div>
                        </div>
                        <div className="metric-value">{summary.total_invoices}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
                            {formatCurrency(summary.total_amount)} volume
                        </div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Total Paid</div>
                            <div style={{ color: '#22c55e' }}>{Icons.dollarSign}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#22c55e' }}>{formatCurrency(summary.total_paid)}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
                            {summary.total_amount > 0 ? `${((summary.total_paid / summary.total_amount) * 100).toFixed(1)}%` : '0%'} collected
                        </div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Outstanding</div>
                            <div style={{ color: '#f59e0b' }}>{Icons.clock}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#f59e0b' }}>{formatCurrency(summary.total_outstanding)}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Pending payment</div>
                    </div>

                    <div className="metric-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                            <div className="metric-label">Overdue</div>
                            <div style={{ color: '#ef4444' }}>{Icons.alertCircle}</div>
                        </div>
                        <div className="metric-value" style={{ color: '#ef4444' }}>{summary.overdue_count}</div>
                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
                            {formatCurrency(summary.overdue_amount)}
                        </div>
                    </div>
                </div>
            )}

            {/* Filters */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '24px' }}>
                <div style={{ position: 'relative', width: '240px' }}>
                    <input
                        type="text"
                        placeholder="Search invoices..."
                        value={filter.search}
                        onChange={(e) => setFilter({ ...filter, search: e.target.value })}
                        className="input"
                        style={{ paddingLeft: '32px' }}
                    />
                    <div style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#64748b' }}>
                        {Icons.search}
                    </div>
                </div>

                <select
                    value={filter.status}
                    onChange={(e) => setFilter({ ...filter, status: e.target.value })}
                    className="input"
                    style={{ width: 'auto' }}
                >
                    <option value="">All Statuses</option>
                    <option value="pending">Pending</option>
                    <option value="approved">Approved</option>
                    <option value="paid">Paid</option>
                    <option value="partially_paid">Partially Paid</option>
                    <option value="rejected">Rejected</option>
                </select>

                <label className="btn btn-secondary" style={{ fontWeight: 400 }}>
                    <input
                        type="checkbox"
                        checked={filter.overdue}
                        onChange={(e) => setFilter({ ...filter, overdue: e.target.checked })}
                        style={{ marginRight: '8px' }}
                    />
                    Overdue Only
                </label>
            </div>

            {/* Invoices Table */}
            <div className="card" style={{ padding: 0 }}>
                {loading ? (
                    <div style={{ padding: '48px', textAlign: 'center', color: '#64748b' }}>Loading invoices...</div>
                ) : invoices.length === 0 ? (
                    <div className="empty-state">
                        <div className="empty-state-icon">{Icons.fileText}</div>
                        <h3 className="empty-state-title">No invoices found</h3>
                        <p className="empty-state-description">Try adjusting your filters or create a new invoice.</p>
                        <button onClick={() => setShowCreateModal(true)} className="btn btn-primary" style={{ marginTop: '16px' }}>
                            Create Invoice
                        </button>
                    </div>
                ) : (
                    <>
                        <div className="scrollable-x">
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        <th>Invoice</th>
                                        <th>Vendor</th>
                                        <th>Date</th>
                                        <th>Due</th>
                                        <th style={{ textAlign: 'right' }}>Amount</th>
                                        <th style={{ textAlign: 'right' }}>Balance</th>
                                        <th style={{ textAlign: 'center' }}>Status</th>
                                        <th style={{ textAlign: 'center' }}>Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {invoices.map((invoice) => (
                                        <tr key={invoice.id}>
                                            <td>
                                                <div style={{ fontWeight: 500, color: 'white' }}>{invoice.invoice_number}</div>
                                                {invoice.po_number && <div style={{ fontSize: '11px', color: '#64748b' }}>PO: {invoice.po_number}</div>}
                                            </td>
                                            <td style={{ color: '#cbd5e1' }}>{invoice.vendor_name || 'N/A'}</td>
                                            <td style={{ color: '#94a3b8' }}>{formatDate(invoice.invoice_date)}</td>
                                            <td>
                                                <span style={{ color: isOverdue(invoice) ? '#ef4444' : '#94a3b8' }}>
                                                    {invoice.due_date ? formatDate(invoice.due_date) : '-'}
                                                </span>
                                            </td>
                                            <td style={{ textAlign: 'right', fontWeight: 500, color: 'white' }}>
                                                {formatCurrency(invoice.total_amount, invoice.currency)}
                                            </td>
                                            <td style={{ textAlign: 'right' }}>
                                                <span style={{ color: invoice.balance_due > 0 ? '#f59e0b' : '#22c55e' }}>
                                                    {formatCurrency(invoice.balance_due, invoice.currency)}
                                                </span>
                                            </td>
                                            <td style={{ textAlign: 'center' }}>
                                                <span className={`badge ${statusBadges[invoice.status] || 'badge-neutral'}`}>
                                                    {invoice.status.replace('_', ' ')}
                                                </span>
                                            </td>
                                            <td style={{ textAlign: 'center' }}>
                                                <div style={{ display: 'flex', justifyContent: 'center', gap: '8px' }}>
                                                    <button className="btn btn-ghost btn-sm" title="View">
                                                        {Icons.eye}
                                                    </button>
                                                    <button className="btn btn-ghost btn-sm" title="Edit">
                                                        {Icons.edit}
                                                    </button>
                                                    {invoice.status === 'pending' && (
                                                        <button className="btn btn-ghost btn-sm text-success" title="Approve">
                                                            {Icons.check}
                                                        </button>
                                                    )}
                                                </div>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        {/* Pagination */}
                        <div style={{ padding: '16px 24px', borderTop: '1px solid var(--color-border)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                            <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
                                Showing {((pagination.page - 1) * pagination.pageSize) + 1} to {Math.min(pagination.page * pagination.pageSize, pagination.total)} of {pagination.total}
                            </p>
                            <div style={{ display: 'flex', gap: '8px' }}>
                                <button
                                    onClick={() => setPagination(prev => ({ ...prev, page: prev.page - 1 }))}
                                    disabled={pagination.page === 1}
                                    className="btn btn-secondary btn-sm"
                                    style={{ opacity: pagination.page === 1 ? 0.5 : 1, pointerEvents: pagination.page === 1 ? 'none' : 'auto' }}
                                >
                                    Previous
                                </button>
                                <button
                                    onClick={() => setPagination(prev => ({ ...prev, page: prev.page + 1 }))}
                                    disabled={pagination.page * pagination.pageSize >= pagination.total}
                                    className="btn btn-secondary btn-sm"
                                    style={{ opacity: pagination.page * pagination.pageSize >= pagination.total ? 0.5 : 1, pointerEvents: pagination.page * pagination.pageSize >= pagination.total ? 'none' : 'auto' }}
                                >
                                    Next
                                </button>
                            </div>
                        </div>
                    </>
                )}
            </div>

            {/* Create Invoice Modal Placeholder */}
            {showCreateModal && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}>
                    <div className="glass-card animate-fade-in" style={{ width: '100%', maxWidth: '500px', background: '#0a0a0a', border: '1px solid #333' }}>
                        <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', marginBottom: '16px' }}>Create New Invoice</h3>
                        <p style={{ color: '#94a3b8', marginBottom: '24px' }}>Invoice creation form coming soon...</p>
                        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                            <button
                                onClick={() => setShowCreateModal(false)}
                                className="btn btn-secondary"
                            >
                                Close
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
