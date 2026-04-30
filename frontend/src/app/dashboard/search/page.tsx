"use client";

import React, { useState, useRef } from 'react';

interface SearchResult {
    id: string;
    score: number;
    title: string;
    snippet: string;
    source_type: string;
    source_index: string;
    metadata: Record<string, any>;
    highlights: string[];
    created_at: string | null;
}

interface Customer360Data {
    customer_id: string;
    customer_name: string;
    health_status: string;
    health_score: number;
    financials: {
        total_revenue: number;
        outstanding_balance: number;
        lifetime_value: number;
        invoices_count: number;
        overdue_invoices: number;
        payment_history_score: number;
    };
    communications: {
        total_interactions: number;
        sentiment_score: number;
        sentiment_trend: string;
        key_topics: string[];
        last_contact: string | null;
    };
    contracts: {
        active_contracts: number;
        expiring_soon: number;
        total_value: number;
    };
    churn_prediction: {
        risk_score: number;
        risk_level: string;
        contributing_factors: Array<{ factor: string; impact: number; detail: string }>;
        recommended_actions: string[];
    };
    insights: string[];
    recommendations: string[];
}

// Source type icons and colors
const sourceConfig: Record<string, { icon: string; color: string; bgColor: string }> = {
    financial_docs: { icon: "📊", color: "text-primary", bgColor: "bg-primary/10" },
    contracts: { icon: "📝", color: "text-purple-400", bgColor: "bg-purple-500/10" },
    communications: { icon: "💬", color: "text-green-400", bgColor: "bg-green-500/10" },
    invoices: { icon: "🧾", color: "text-amber-400", bgColor: "bg-amber-500/10" },
    knowledge_base: { icon: "📚", color: "text-cyan-400", bgColor: "bg-cyan-500/10" },
};

// Health status colors
const healthColors: Record<string, string> = {
    excellent: "badge-success",
    good: "badge-info",
    at_risk: "badge-warning",
    critical: "badge-danger",
};

// Icons
const Icons = {
    search: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
        </svg>
    ),
    filter: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    arrowRight: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="5" y1="12" x2="19" y2="12" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="12 5 19 12 12 19" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendingUp: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="17 6 23 6 23 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendingDown: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="23 18 13.5 8.5 8.5 13.5 1 6" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="17 18 23 18 23 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    activity: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alert: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
            <line x1="12" y1="9" x2="12" y2="13"></line>
            <line x1="12" y1="17" x2="12.01" y2="17"></line>
        </svg>
    ),
    lightbulb: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M9 21h6a2 2 0 0 1 2 2v1h-10v-1a2 2 0 0 1 2-2zm0-2h6v-1a1 1 0 0 1-1-1v-4.5a3.5 3.5 0 0 0-7 0v4.5a1 1 0 0 1-1 1v1z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M9 10a.5.5 0 0 0 1 0V9a.5.5 0 0 0-1 0v1a5 5 0 0 0 5 5h1a.5.5 0 0 0 0-1h-1a.5.5 0 0 0 0 1" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

export default function SemanticSearchPage() {
    const [query, setQuery] = useState("");
    const [results, setResults] = useState<SearchResult[]>([]);
    const [isSearching, setIsSearching] = useState(false);
    const [searchTime, setSearchTime] = useState<number | null>(null);
    const [selectedIndexes, setSelectedIndexes] = useState<string[]>([]);
    const [showFilters, setShowFilters] = useState(false);
    const [customerId, setCustomerId] = useState("");
    const [customer360, setCustomer360] = useState<Customer360Data | null>(null);
    const [isLoadingCustomer, setIsLoadingCustomer] = useState(false);
    const [activeTab, setActiveTab] = useState<"search" | "customer360">("search");
    const searchInputRef = useRef<HTMLInputElement>(null);

    const indexes = [
        { id: "financial_docs", name: "Financial Documents" },
        { id: "contracts", name: "Contracts" },
        { id: "communications", name: "Communications" },
        { id: "invoices", name: "Invoices" },
        { id: "knowledge_base", name: "Knowledge Base" },
    ];

    const handleSearch = async () => {
        if (!query.trim()) return;

        setIsSearching(true);
        setResults([]);

        try {
            const response = await fetch('/api/v1/search/semantic', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: query,
                    indexes: selectedIndexes.length > 0 ? selectedIndexes : null,
                    top_k: 20,
                    min_score: 0.0,
                }),
            });

            if (response.ok) {
                const data = await response.json();
                setResults(data.results || []);
                setSearchTime(data.search_time_ms);
            }
        } catch (error) {
            console.error('Search failed:', error);
        } finally {
            setIsSearching(false);
        }
    };

    const handleCustomer360 = async () => {
        if (!customerId.trim()) return;

        setIsLoadingCustomer(true);
        setCustomer360(null);

        try {
            const response = await fetch(`/api/v1/search/customer-360/${encodeURIComponent(customerId)}`);

            if (response.ok) {
                const data = await response.json();
                setCustomer360(data);
            }
        } catch (error) {
            console.error('Customer 360 failed:', error);
        } finally {
            setIsLoadingCustomer(false);
        }
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter') {
            if (activeTab === 'search') {
                handleSearch();
            } else {
                handleCustomer360();
            }
        }
    };

    const toggleIndex = (indexId: string) => {
        setSelectedIndexes(prev =>
            prev.includes(indexId)
                ? prev.filter(id => id !== indexId)
                : [...prev, indexId]
        );
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Search & Intelligence</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Semantic search and Customer 360 insights</p>
                </div>
            </div>

            {/* Tabs */}
            <div style={{ display: 'flex', gap: '4px', marginBottom: '32px', background: 'rgba(255, 255, 255, 0.03)', padding: '4px', borderRadius: '12px', width: 'fit-content' }}>
                <button
                    onClick={() => setActiveTab("search")}
                    className={`btn btn-sm ${activeTab === "search" ? 'btn-secondary' : 'btn-ghost'}`}
                    style={{ background: activeTab === "search" ? 'rgba(255, 255, 255, 0.1)' : 'transparent', color: activeTab === "search" ? 'white' : '#94a3b8' }}
                >
                    🔍 Semantic Search
                </button>
                <button
                    onClick={() => setActiveTab("customer360")}
                    className={`btn btn-sm ${activeTab === "customer360" ? 'btn-secondary' : 'btn-ghost'}`}
                    style={{ background: activeTab === "customer360" ? 'rgba(255, 255, 255, 0.1)' : 'transparent', color: activeTab === "customer360" ? 'white' : '#94a3b8' }}
                >
                    👤 Customer 360
                </button>
            </div>

            {/* Search Tab */}
            {activeTab === "search" && (
                <div style={{ maxWidth: '800px', margin: '0 auto' }}>
                    {/* Search Input */}
                    <div style={{ marginBottom: '32px' }}>
                        <div style={{ position: 'relative', marginBottom: '16px' }}>
                            <input
                                ref={searchInputRef}
                                type="text"
                                value={query}
                                onChange={(e) => setQuery(e.target.value)}
                                onKeyDown={handleKeyDown}
                                placeholder="Ask anything about your financial data..."
                                className="input"
                                style={{
                                    padding: '24px 24px 24px 56px',
                                    fontSize: '18px',
                                    borderRadius: '16px',
                                    background: 'rgba(0,0,0,0.5)',
                                    border: '1px solid rgba(255,255,255,0.1)'
                                }}
                            />
                            <div style={{ position: 'absolute', left: '20px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }}>{Icons.search}</div>
                            <button
                                onClick={handleSearch}
                                disabled={isSearching || !query.trim()}
                                className="btn btn-primary"
                                style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)' }}
                            >
                                {isSearching ? "Searching..." : "Search"}
                            </button>
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                            <button
                                onClick={() => setShowFilters(!showFilters)}
                                className={`btn btn-sm ${showFilters ? 'btn-secondary' : 'btn-ghost'}`}
                                style={{ gap: '6px' }}
                            >
                                {Icons.filter} Options
                            </button>

                            {showFilters && indexes.map((index) => (
                                <button
                                    key={index.id}
                                    onClick={() => toggleIndex(index.id)}
                                    className={`btn btn-sm ${selectedIndexes.includes(index.id) ? 'btn-secondary' : 'btn-ghost'}`}
                                    style={{
                                        borderRadius: '20px',
                                        fontSize: '12px',
                                        background: selectedIndexes.includes(index.id) ? 'rgba(56, 189, 248, 0.1)' : 'rgba(255,255,255,0.05)',
                                        color: selectedIndexes.includes(index.id) ? '#38bdf8' : '#94a3b8',
                                        border: selectedIndexes.includes(index.id) ? '1px solid rgba(56, 189, 248, 0.3)' : '1px solid transparent'
                                    }}
                                >
                                    {selectedIndexes.includes(index.id) && Icons.check}
                                    {index.name}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Search Stats */}
                    {searchTime !== null && (
                        <div style={{ fontSize: '13px', color: '#64748b', marginBottom: '24px', textAlign: 'center' }}>
                            Found {results.length} results in {searchTime.toFixed(0)}ms
                        </div>
                    )}

                    {/* Results */}
                    {isSearching ? (
                        <div style={{ textAlign: 'center', padding: '64px' }}>
                            <div className="animate-spin" style={{ width: '32px', height: '32px', border: '3px solid rgba(255,255,255,0.1)', borderTopColor: '#38bdf8', borderRadius: '50%', margin: '0 auto 16px' }}></div>
                            <p style={{ color: '#94a3b8' }}>Searching knowledge base...</p>
                        </div>
                    ) : results.length > 0 ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                            {results.map((result, index) => {
                                const config = sourceConfig[result.source_type] || { icon: "📄", color: "text-gray-400", bgColor: "bg-gray-500/20" };

                                return (
                                    <div
                                        key={result.id}
                                        className="card card-hover"
                                        style={{ padding: '24px' }}
                                    >
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                                            <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                                                <div style={{ fontSize: '24px' }}>{config.icon}</div>
                                                <div>
                                                    <h3 style={{ fontSize: '16px', fontWeight: 600, color: '#38bdf8', margin: 0 }}>{result.title}</h3>
                                                    <div style={{ display: 'flex', gap: '8px', fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                                                        <span style={{ textTransform: 'capitalize' }}>{result.source_type.replace('_', ' ')}</span>
                                                        <span>•</span>
                                                        <span>Score: {(result.score * 100).toFixed(1)}%</span>
                                                    </div>
                                                </div>
                                            </div>
                                            <span className="badge badge-neutral">#{index + 1}</span>
                                        </div>

                                        <p style={{ fontSize: '14px', lineHeight: '1.6', color: '#cbd5e1', marginBottom: '16px' }}>
                                            {result.snippet}
                                        </p>

                                        {/* Metadata chips */}
                                        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                                            {Object.entries(result.metadata)
                                                .filter(([key]) => !['text', 'indexed_at', 'parent_id', 'chunk_index', 'chunk_start', 'total_chunks'].includes(key))
                                                .slice(0, 4)
                                                .map(([key, value]) => (
                                                    <span
                                                        key={key}
                                                        className="badge badge-neutral"
                                                        style={{ fontSize: '11px', background: 'rgba(255,255,255,0.03)' }}
                                                    >
                                                        {key}: {String(value).substring(0, 30)}
                                                    </span>
                                                ))
                                            }
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    ) : query && !isSearching ? (
                        <div className="card empty-state">
                            <div className="empty-state-icon">{Icons.search}</div>
                            <h3 className="empty-state-title">No Results Found</h3>
                            <p className="empty-state-description">Try a different search query or adjust filters</p>
                        </div>
                    ) : (
                        <div className="card empty-state">
                            <div className="empty-state-icon">{Icons.lightbulb}</div>
                            <h3 className="empty-state-title">Semantic Search</h3>
                            <p className="empty-state-description">Search your financial data using natural language questions.</p>
                            <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '12px', marginTop: '24px' }}>
                                {[
                                    "Show me overdue invoices from last month",
                                    "Find contracts expiring this quarter",
                                    "Recent communications about billing issues"
                                ].map((example) => (
                                    <button
                                        key={example}
                                        onClick={() => {
                                            setQuery(example);
                                            searchInputRef.current?.focus();
                                        }}
                                        className="btn btn-secondary btn-sm"
                                    >
                                        "{example}"
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* Customer 360 Tab */}
            {activeTab === "customer360" && (
                <div>
                    {/* Customer Search */}
                    <div style={{ maxWidth: '400px', margin: '0 auto 48px', position: 'relative' }}>
                        <input
                            type="text"
                            value={customerId}
                            onChange={(e) => setCustomerId(e.target.value)}
                            onKeyDown={handleKeyDown}
                            placeholder="Enter customer ID..."
                            className="input"
                            style={{ paddingRight: '120px' }}
                        />
                        <button
                            onClick={handleCustomer360}
                            disabled={isLoadingCustomer || !customerId.trim()}
                            className="btn btn-primary btn-sm"
                            style={{ position: 'absolute', right: '8px', top: '50%', transform: 'translateY(-50%)' }}
                        >
                            {isLoadingCustomer ? "Loading..." : "View 360"}
                        </button>
                    </div>

                    {/* Customer 360 View */}
                    {customer360 && !isLoadingCustomer ? (
                        <div className="animate-fade-in text-white">
                            {/* Header Card */}
                            <div className="card" style={{ marginBottom: '24px', background: 'linear-gradient(to right, rgba(255,255,255,0.05), transparent)' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                    <div>
                                        <h2 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '4px' }}>{customer360.customer_name}</h2>
                                        <p style={{ color: '#94a3b8' }}>ID: {customer360.customer_id}</p>
                                    </div>
                                    <div style={{ textAlign: 'right' }}>
                                        <span className={`badge ${healthColors[customer360.health_status] || 'badge-neutral'}`} style={{ fontSize: '14px', padding: '6px 12px' }}>
                                            {customer360.health_status.replace('_', ' ').toUpperCase()}
                                        </span>
                                        <div style={{ fontSize: '32px', fontWeight: 700, marginTop: '8px' }}>
                                            {customer360.health_score.toFixed(0)}
                                            <span style={{ fontSize: '16px', color: '#64748b', fontWeight: 400 }}>/100</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '24px', marginBottom: '24px' }}>
                                {/* Financials */}
                                <div className="card">
                                    <h3 className="section-title" style={{ marginBottom: '16px' }}>💰 Financial Summary</h3>
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Lifetime Value</span>
                                            <span style={{ fontWeight: 600 }}>${customer360.financials.lifetime_value.toLocaleString()}</span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Total Revenue</span>
                                            <span style={{ fontWeight: 600 }}>${customer360.financials.total_revenue.toLocaleString()}</span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Outstanding</span>
                                            <span style={{ fontWeight: 600, color: customer360.financials.outstanding_balance > 0 ? '#fbbf24' : '#22c55e' }}>
                                                ${customer360.financials.outstanding_balance.toLocaleString()}
                                            </span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Payment Score</span>
                                            <span style={{ fontWeight: 600 }}>{customer360.financials.payment_history_score.toFixed(0)}%</span>
                                        </div>
                                    </div>
                                </div>

                                {/* Communications */}
                                <div className="card">
                                    <h3 className="section-title" style={{ marginBottom: '16px' }}>💬 Communications</h3>
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Interactions</span>
                                            <span style={{ fontWeight: 600 }}>{customer360.communications.total_interactions}</span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Sentiment</span>
                                            <span style={{ fontWeight: 600, color: customer360.communications.sentiment_score >= 0 ? '#22c55e' : '#ef4444' }}>
                                                {customer360.communications.sentiment_score >= 0 ? "+" : ""}
                                                {(customer360.communications.sentiment_score * 100).toFixed(0)}%
                                            </span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Trend</span>
                                            <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                                                {customer360.communications.sentiment_trend === "improving" ? <span style={{ color: '#22c55e' }}>{Icons.trendingUp}</span> :
                                                    customer360.communications.sentiment_trend === "declining" ? <span style={{ color: '#ef4444' }}>{Icons.trendingDown}</span> : <span>➡️</span>}
                                                {customer360.communications.sentiment_trend}
                                            </span>
                                        </div>
                                        {customer360.communications.key_topics.length > 0 && (
                                            <div style={{ marginTop: '8px' }}>
                                                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '4px' }}>Key Topics</div>
                                                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                                                    {customer360.communications.key_topics.slice(0, 3).map((topic) => (
                                                        <span key={topic} className="badge badge-neutral" style={{ fontSize: '11px' }}>{topic}</span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                </div>

                                {/* Contracts */}
                                <div className="card">
                                    <h3 className="section-title" style={{ marginBottom: '16px' }}>📝 Contracts</h3>
                                    <div style={{ display: 'grid', gap: '12px' }}>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Active Contracts</span>
                                            <span style={{ fontWeight: 600 }}>{customer360.contracts.active_contracts}</span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Expiring Soon</span>
                                            <span style={{ fontWeight: 600, color: customer360.contracts.expiring_soon > 0 ? '#fbbf24' : '#94a3b8' }}>
                                                {customer360.contracts.expiring_soon}
                                            </span>
                                        </div>
                                        <div className="flex justify-between items-center">
                                            <span style={{ color: '#94a3b8' }}>Total Value</span>
                                            <span style={{ fontWeight: 600 }}>${customer360.contracts.total_value.toLocaleString()}</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Churn Risk */}
                            <div className="card" style={{ marginBottom: '24px' }}>
                                <h3 className="section-title" style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    {Icons.alert} Churn Risk Analysis
                                </h3>
                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '32px' }}>
                                    <div>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '24px' }}>
                                            <div style={{ fontSize: '32px', fontWeight: 800 }}>
                                                {customer360.churn_prediction.risk_score.toFixed(0)}%
                                            </div>
                                            <span className={`badge ${customer360.churn_prediction.risk_level === 'low' ? 'badge-success' : customer360.churn_prediction.risk_level === 'medium' ? 'badge-warning' : 'badge-danger'}`}>
                                                {customer360.churn_prediction.risk_level.toUpperCase()} RISK
                                            </span>
                                        </div>

                                        {customer360.churn_prediction.contributing_factors.length > 0 && (
                                            <div>
                                                <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '12px' }}>Contributing Factors</div>
                                                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                                                    {customer360.churn_prediction.contributing_factors.map((factor, i) => (
                                                        <div key={i}>
                                                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px', fontSize: '13px' }}>
                                                                <span>{factor.detail}</span>
                                                                <span style={{ color: '#94a3b8' }}>{factor.impact}% impact</span>
                                                            </div>
                                                            <div style={{ height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                                                                <div style={{ height: '100%', width: `${Math.min(factor.impact, 100)}%`, background: '#ef4444', borderRadius: '3px' }}></div>
                                                            </div>
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>

                                    <div>
                                        {customer360.churn_prediction.recommended_actions.length > 0 && (
                                            <div>
                                                <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '12px' }}>Recommended Actions</div>
                                                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                                                    {customer360.churn_prediction.recommended_actions.map((action, i) => (
                                                        <div key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', fontSize: '14px', background: 'rgba(56, 189, 248, 0.1)', padding: '12px', borderRadius: '8px', border: '1px solid rgba(56, 189, 248, 0.2)' }}>
                                                            <span style={{ color: '#38bdf8' }}>{Icons.arrowRight}</span>
                                                            {action}
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </div>

                            {/* Insights */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '24px' }}>
                                {customer360.insights.length > 0 && (
                                    <div className="card">
                                        <h3 className="section-title" style={{ marginBottom: '16px' }}>{Icons.lightbulb} Key Insights</h3>
                                        <ul style={{ paddingLeft: '20px', margin: 0, color: '#94a3b8' }}>
                                            {customer360.insights.map((insight, i) => (
                                                <li key={i} style={{ marginBottom: '8px' }}>{insight}</li>
                                            ))}
                                        </ul>
                                    </div>
                                )}
                                {customer360.recommendations.length > 0 && (
                                    <div className="card">
                                        <h3 className="section-title" style={{ marginBottom: '16px' }}>🎯 Recommendations</h3>
                                        <ul style={{ paddingLeft: '20px', margin: 0, color: '#94a3b8' }}>
                                            {customer360.recommendations.map((rec, i) => (
                                                <li key={i} style={{ marginBottom: '8px' }}>{rec}</li>
                                            ))}
                                        </ul>
                                    </div>
                                )}
                            </div>
                        </div>
                    ) : (
                        <div className="empty-state">
                            <div className="empty-state-icon">👤</div>
                            <h3 className="empty-state-title">Customer 360 View</h3>
                            <p className="empty-state-description">Enter a customer ID to view their complete profile.</p>
                            <div style={{ display: 'flex', gap: '8px', marginTop: '16px' }}>
                                {["CUST-001", "CUST-002", "ACME-CORP"].map((example) => (
                                    <button
                                        key={example}
                                        onClick={() => setCustomerId(example)}
                                        className="btn btn-secondary btn-sm"
                                    >
                                        {example}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
