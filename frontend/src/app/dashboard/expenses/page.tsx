'use client';

import { useState, useEffect } from 'react';
import { getToken } from '@/lib/api';

// Icons
const Icons = {
    plus: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="12" y1="5" x2="12" y2="19" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="5" y1="12" x2="19" y2="12" strokeLinecap="round" strokeLinejoin="round" />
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
    creditCard: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="1" y="4" width="22" height="16" rx="2" ry="2" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="1" y1="10" x2="23" y2="10" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="12 6 12 12 16 14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    checkCircle: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="22 4 12 14.01 9 11.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    dollarSign: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <line x1="12" y1="1" x2="12" y2="23" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    paperclip: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alertTriangle: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="9" x2="12" y2="13" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="17" x2="12.01" y2="17" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    edit: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    send: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="22" y1="2" x2="11" y2="13" strokeLinecap="round" strokeLinejoin="round" />
            <polygon points="22 2 15 22 11 13 2 9 22 2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

interface Expense {
    id: string;
    employee_id: number;
    employee_name: string | null;
    merchant_name: string;
    amount: number;
    currency: string;
    category: string;
    transaction_date: string;
    description: string | null;
    business_purpose: string | null;
    status: string;
    receipt_attached: boolean;
    submitted_at: string | null;
    approved_at: string | null;
    approved_by: number | null;
    reimbursement_amount: number | null;
    reimbursement_date: string | null;
    policy_violations: string[];
    created_at: string;
}

interface ExpenseCategory {
    id: string;
    name: string;
    daily_limit: number;
    requires_receipt: boolean;
}

const statusBadges: Record<string, string> = {
    draft: 'badge-neutral',
    submitted: 'badge-warning',
    approved: 'badge-success',
    rejected: 'badge-danger',
    reimbursed: 'badge-info',
};

const categoryIcons: Record<string, string> = {
    meals: '🍽️',
    travel: '✈️',
    supplies: '📦',
    software: '💻',
    entertainment: '🎭',
    transportation: '🚗',
    communications: '📱',
    other: '📋',
};

export default function ExpensesPage() {
    const [expenses, setExpenses] = useState<Expense[]>([]);
    const [categories, setCategories] = useState<ExpenseCategory[]>([]);
    const [loading, setLoading] = useState(true);
    const [filter, setFilter] = useState({
        status: '',
        category: '',
    });
    const [summary, setSummary] = useState({
        total: 0,
        pending: 0,
        approved: 0,
        count: 0,
    });
    const [showCreateModal, setShowCreateModal] = useState(false);
    const [newExpense, setNewExpense] = useState({
        merchant_name: '',
        amount: '',
        category: 'meals',
        transaction_date: new Date().toISOString().split('T')[0],
        description: '',
        business_purpose: '',
    });

    useEffect(() => {
        fetchExpenses();
        fetchCategories();
    }, [filter]);

    const fetchExpenses = async () => {
        setLoading(true);
        try {
            const token = getToken();
            if (!token) return;

            const params = new URLSearchParams();
            if (filter.status) params.append('status', filter.status);
            if (filter.category) params.append('category', filter.category);

            const response = await fetch(`/api/v1/expenses?${params}`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setExpenses(data.items);
                setSummary({
                    total: data.summary.total_amount,
                    pending: data.summary.pending_amount,
                    approved: data.summary.approved_amount,
                    count: data.summary.expense_count,
                });
            }
        } catch (error) {
            console.error('Failed to fetch expenses:', error);
        } finally {
            setLoading(false);
        }
    };

    const fetchCategories = async () => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/expenses/categories`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setCategories(data);
            }
        } catch (error) {
            console.error('Failed to fetch categories:', error);
        }
    };

    const handleCreateExpense = async () => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/expenses`, {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    ...newExpense,
                    amount: parseFloat(newExpense.amount),
                    transaction_date: new Date(newExpense.transaction_date).toISOString(),
                }),
            });

            if (response.ok) {
                setShowCreateModal(false);
                setNewExpense({
                    merchant_name: '',
                    amount: '',
                    category: 'meals',
                    transaction_date: new Date().toISOString().split('T')[0],
                    description: '',
                    business_purpose: '',
                });
                fetchExpenses();
            }
        } catch (error) {
            console.error('Failed to create expense:', error);
        }
    };

    const handleSubmitExpense = async (expenseId: string) => {
        try {
            const token = getToken();
            if (!token) return;

            const response = await fetch(`/api/v1/expenses/${expenseId}/submit`, {
                method: 'POST',
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                fetchExpenses();
            }
        } catch (error) {
            console.error('Failed to submit expense:', error);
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

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Expenses</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Manage and track company expenses</p>
                </div>
                <div style={{ display: 'flex', gap: '12px' }}>
                    <button onClick={fetchExpenses} className="btn btn-secondary btn-sm">
                        {Icons.refresh}
                        Refresh
                    </button>
                    <button
                        onClick={() => setShowCreateModal(true)}
                        className="btn btn-primary"
                    >
                        {Icons.plus}
                        New Expense
                    </button>
                </div>
            </div>

            {/* Summary Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                <div className="metric-card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                        <div className="metric-label">Total Expenses</div>
                        <div style={{ color: '#a855f7' }}>{Icons.creditCard}</div>
                    </div>
                    <div className="metric-value" style={{ color: '#a855f7' }}>{summary.count}</div>
                    <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>{formatCurrency(summary.total)} total</div>
                </div>

                <div className="metric-card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                        <div className="metric-label">Pending Approval</div>
                        <div style={{ color: '#f59e0b' }}>{Icons.clock}</div>
                    </div>
                    <div className="metric-value" style={{ color: '#f59e0b' }}>{formatCurrency(summary.pending)}</div>
                    <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Awaiting review</div>
                </div>

                <div className="metric-card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                        <div className="metric-label">Approved</div>
                        <div style={{ color: '#22c55e' }}>{Icons.checkCircle}</div>
                    </div>
                    <div className="metric-value" style={{ color: '#22c55e' }}>{formatCurrency(summary.approved)}</div>
                    <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Ready for payout</div>
                </div>

                <div className="metric-card">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                        <div className="metric-label">This Month</div>
                        <div style={{ color: '#38bdf8' }}>{Icons.dollarSign}</div>
                    </div>
                    <div className="metric-value">{formatCurrency(summary.total)}</div>
                    <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>Estimated spend</div>
                </div>
            </div>

            {/* Filters */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px', marginBottom: '24px' }}>
                <select
                    value={filter.status}
                    onChange={(e) => setFilter({ ...filter, status: e.target.value })}
                    className="input"
                    style={{ width: 'auto' }}
                >
                    <option value="">All Statuses</option>
                    <option value="draft">Draft</option>
                    <option value="submitted">Submitted</option>
                    <option value="approved">Approved</option>
                    <option value="rejected">Rejected</option>
                </select>

                <select
                    value={filter.category}
                    onChange={(e) => setFilter({ ...filter, category: e.target.value })}
                    className="input"
                    style={{ width: 'auto' }}
                >
                    <option value="">All Categories</option>
                    {categories.map((cat) => (
                        <option key={cat.id} value={cat.id}>{cat.name}</option>
                    ))}
                </select>
            </div>

            {/* Expenses List */}
            {loading ? (
                <div className="card" style={{ padding: '48px', textAlign: 'center', color: '#64748b' }}>Loading expenses...</div>
            ) : expenses.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-state-icon">{Icons.creditCard}</div>
                    <h3 className="empty-state-title">No expenses yet</h3>
                    <p className="empty-state-description">Submit your first expense report to get started.</p>
                    <button
                        onClick={() => setShowCreateModal(true)}
                        className="btn btn-primary"
                        style={{ marginTop: '16px' }}
                    >
                        Add Expense
                    </button>
                </div>
            ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '16px' }}>
                    {expenses.map((expense) => (
                        <div
                            key={expense.id}
                            className="card card-hover"
                            style={{ display: 'flex', flexDirection: 'column', height: '100%' }}
                        >
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                                <div style={{ display: 'flex', gap: '12px' }}>
                                    <div style={{
                                        width: '40px', height: '40px',
                                        background: 'rgba(56, 189, 248, 0.1)',
                                        borderRadius: '10px',
                                        display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '18px'
                                    }}>
                                        {categoryIcons[expense.category] || '📋'}
                                    </div>
                                    <div>
                                        <h3 style={{ fontSize: '14px', fontWeight: 600, color: 'white', margin: 0 }}>{expense.merchant_name}</h3>
                                        <p style={{ fontSize: '12px', color: '#94a3b8', textTransform: 'capitalize' }}>{expense.category}</p>
                                    </div>
                                </div>
                                <span className={`badge ${statusBadges[expense.status] || 'badge-neutral'}`}>
                                    {expense.status}
                                </span>
                            </div>

                            <div style={{ marginBottom: '12px' }}>
                                <div style={{ fontSize: '20px', fontWeight: 700, color: 'white' }}>{formatCurrency(expense.amount, expense.currency)}</div>
                                <div style={{ fontSize: '12px', color: '#64748b' }}>{formatDate(expense.transaction_date)}</div>
                            </div>

                            {expense.description && (
                                <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>
                                    {expense.description}
                                </p>
                            )}

                            {expense.policy_violations.length > 0 && (
                                <div style={{ marginBottom: '16px' }}>
                                    {expense.policy_violations.map((violation, idx) => (
                                        <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: '#f59e0b', background: 'rgba(245, 158, 11, 0.1)', padding: '6px 8px', borderRadius: '6px', marginBottom: '4px' }}>
                                            {Icons.alertTriangle}
                                            {violation}
                                        </div>
                                    ))}
                                </div>
                            )}

                            <div className="divider"></div>

                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '4px', color: expense.receipt_attached ? '#22c55e' : '#64748b' }}>
                                    {Icons.paperclip}
                                    {expense.receipt_attached ? 'Receipt' : 'No Receipt'}
                                </div>

                                <div style={{ display: 'flex', gap: '8px' }}>
                                    {expense.status === 'draft' && (
                                        <>
                                            <button className="btn btn-ghost btn-sm" title="Edit">
                                                {Icons.edit}
                                            </button>
                                            <button
                                                onClick={() => handleSubmitExpense(expense.id)}
                                                className="btn btn-primary btn-sm"
                                                style={{ fontSize: '11px', padding: '4px 8px' }}
                                            >
                                                Submit
                                            </button>
                                        </>
                                    )}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Create Expense Modal */}
            {showCreateModal && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}>
                    <div className="glass-card animate-fade-in" style={{ width: '100%', maxWidth: '500px', background: '#0a0a0a', border: '1px solid #333' }}>
                        <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'white', marginBottom: '24px' }}>Add New Expense</h3>

                        <div style={{ display: 'grid', gap: '16px' }}>
                            <div>
                                <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Merchant Name *</label>
                                <input
                                    type="text"
                                    value={newExpense.merchant_name}
                                    onChange={(e) => setNewExpense({ ...newExpense, merchant_name: e.target.value })}
                                    placeholder="e.g., Starbucks"
                                    className="input"
                                />
                            </div>

                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                                <div>
                                    <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Amount *</label>
                                    <input
                                        type="number"
                                        step="0.01"
                                        value={newExpense.amount}
                                        onChange={(e) => setNewExpense({ ...newExpense, amount: e.target.value })}
                                        placeholder="0.00"
                                        className="input"
                                    />
                                </div>
                                <div>
                                    <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Category *</label>
                                    <select
                                        value={newExpense.category}
                                        onChange={(e) => setNewExpense({ ...newExpense, category: e.target.value })}
                                        className="input"
                                    >
                                        {categories.map((cat) => (
                                            <option key={cat.id} value={cat.id}>{cat.name}</option>
                                        ))}
                                    </select>
                                </div>
                            </div>

                            <div>
                                <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Date *</label>
                                <input
                                    type="date"
                                    value={newExpense.transaction_date}
                                    onChange={(e) => setNewExpense({ ...newExpense, transaction_date: e.target.value })}
                                    className="input"
                                />
                            </div>

                            <div>
                                <label className="metric-label" style={{ marginBottom: '6px', display: 'block' }}>Description</label>
                                <textarea
                                    value={newExpense.description}
                                    onChange={(e) => setNewExpense({ ...newExpense, description: e.target.value })}
                                    placeholder="Purpose of expense..."
                                    className="input"
                                    rows={2}
                                    style={{ resize: 'none' }}
                                />
                            </div>

                            {/* Business Purpose if needed */}
                        </div>

                        <div style={{ display: 'flex', gap: '12px', marginTop: '24px' }}>
                            <button
                                onClick={() => setShowCreateModal(false)}
                                className="btn btn-secondary"
                                style={{ flex: 1 }}
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleCreateExpense}
                                disabled={!newExpense.merchant_name || !newExpense.amount}
                                className="btn btn-primary"
                                style={{ flex: 1, opacity: (!newExpense.merchant_name || !newExpense.amount) ? 0.5 : 1 }}
                            >
                                Save Expense
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
