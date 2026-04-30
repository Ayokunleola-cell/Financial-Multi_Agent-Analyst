'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { watchlist as watchlistApi, type Watchlist, type StockQuote } from '@/lib/api';
import { formatCurrency, formatPercent } from '@/lib/utils';

// SVG Icons
const Icons = {
    plus: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 5v14M5 12h14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    star: (
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendUp: (
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M23 6l-9.5 9.5-5-5L1 18" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M17 6h6v6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    x: (
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 6L6 18M6 6l12 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

export default function WatchlistPage() {
    const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
    const [selectedWatchlist, setSelectedWatchlist] = useState<number | null>(null);
    const [quotes, setQuotes] = useState<StockQuote[]>([]);
    const [loading, setLoading] = useState(true);
    const [newWatchlistName, setNewWatchlistName] = useState('');
    const [newTicker, setNewTicker] = useState('');
    const [showModal, setShowModal] = useState(false);

    useEffect(() => {
        loadWatchlists();
    }, []);

    const loadWatchlists = async () => {
        try {
            const lists = await watchlistApi.list();
            setWatchlists(lists);
            if (lists.length > 0 && !selectedWatchlist) {
                setSelectedWatchlist(lists[0].id);
                loadQuotes(lists[0].id);
            }
        } catch (error) {
            console.error('Failed to load watchlists:', error);
        } finally {
            setLoading(false);
        }
    };

    const loadQuotes = async (id: number) => {
        try {
            const data = await watchlistApi.getQuotes(id);
            setQuotes(data.quotes);
        } catch (error) {
            setQuotes([]);
        }
    };

    const handleSelectWatchlist = (id: number) => {
        setSelectedWatchlist(id);
        loadQuotes(id);
    };

    const handleCreateWatchlist = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!newWatchlistName.trim()) return;
        try {
            const newList = await watchlistApi.create(newWatchlistName.trim());
            setWatchlists([...watchlists, newList]);
            setNewWatchlistName('');
            setShowModal(false);
            setSelectedWatchlist(newList.id);
        } catch (error) {
            console.error('Failed to create watchlist:', error);
        }
    };

    const handleAddTicker = async () => {
        if (!selectedWatchlist || !newTicker.trim()) return;
        try {
            await watchlistApi.addTicker(selectedWatchlist, newTicker.trim().toUpperCase());
            setNewTicker('');
            loadQuotes(selectedWatchlist);
            loadWatchlists();
        } catch (error) {
            console.error('Failed to add ticker:', error);
        }
    };

    const handleRemoveTicker = async (ticker: string) => {
        if (!selectedWatchlist) return;
        try {
            await watchlistApi.removeTicker(selectedWatchlist, ticker);
            loadQuotes(selectedWatchlist);
            loadWatchlists();
        } catch (error) {
            console.error('Failed to remove ticker:', error);
        }
    };

    const currentWatchlist = watchlists.find(w => w.id === selectedWatchlist);

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Watchlists</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Track your favorite stocks</p>
                </div>
                <button onClick={() => setShowModal(true)} className="btn btn-primary">
                    {Icons.plus}
                    New Watchlist
                </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr', gap: '24px' }}>
                {/* Sidebar - Watchlist List */}
                <div className="card" style={{ padding: '16px', height: 'fit-content' }}>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', marginBottom: '12px', padding: '0 8px' }}>
                        Your Watchlists
                    </div>
                    {loading ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            {[1, 2, 3].map(i => <div key={i} className="skeleton" style={{ height: '52px' }}></div>)}
                        </div>
                    ) : watchlists.length === 0 ? (
                        <div className="empty-state" style={{ padding: '32px 16px' }}>
                            <div style={{ color: '#38bdf8', marginBottom: '8px' }}>{Icons.star}</div>
                            <div style={{ fontSize: '13px', color: '#64748b' }}>No watchlists yet</div>
                        </div>
                    ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                            {watchlists.map(list => (
                                <div
                                    key={list.id}
                                    onClick={() => handleSelectWatchlist(list.id)}
                                    style={{
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        padding: '12px',
                                        borderRadius: '10px',
                                        cursor: 'pointer',
                                        background: selectedWatchlist === list.id ? 'rgba(56, 189, 248, 0.15)' : 'transparent',
                                        border: selectedWatchlist === list.id ? '1px solid rgba(56, 189, 248, 0.3)' : '1px solid transparent'
                                    }}
                                >
                                    <div>
                                        <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>{list.name}</div>
                                        <div style={{ fontSize: '13px', color: '#64748b' }}>{list.tickers.length} stocks</div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Main Content */}
                <div>
                    {currentWatchlist ? (
                        <div className="card" style={{ padding: 0 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '20px 24px', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                                <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>{currentWatchlist.name}</h2>
                                <div style={{ display: 'flex', gap: '8px' }}>
                                    <input
                                        type="text"
                                        value={newTicker}
                                        onChange={(e) => setNewTicker(e.target.value.toUpperCase())}
                                        placeholder="Add ticker..."
                                        className="input"
                                        style={{ width: '120px', padding: '10px 14px' }}
                                        onKeyDown={(e) => e.key === 'Enter' && handleAddTicker()}
                                    />
                                    <button onClick={handleAddTicker} className="btn btn-primary btn-sm">Add</button>
                                </div>
                            </div>

                            {quotes.length === 0 ? (
                                <div className="empty-state">
                                    <div style={{ color: '#38bdf8', marginBottom: '12px' }}>{Icons.trendUp}</div>
                                    <div style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '4px' }}>No stocks yet</div>
                                    <div style={{ fontSize: '13px', color: '#64748b' }}>Add tickers to start tracking</div>
                                </div>
                            ) : (
                                <div style={{ overflowX: 'auto' }}>
                                    <table className="data-table">
                                        <thead>
                                            <tr>
                                                <th>Symbol</th>
                                                <th>Name</th>
                                                <th style={{ textAlign: 'right' }}>Price</th>
                                                <th style={{ textAlign: 'right' }}>Change</th>
                                                <th style={{ textAlign: 'right' }}>Volume</th>
                                                <th></th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {quotes.map(quote => {
                                                const change = quote.previous_close ? ((quote.price - quote.previous_close) / quote.previous_close) * 100 : 0;
                                                return (
                                                    <tr key={quote.ticker}>
                                                        <td>
                                                            <Link href={`/dashboard/analyze?ticker=${quote.ticker}`} style={{ fontWeight: 600, color: 'white', textDecoration: 'none' }}>
                                                                {quote.ticker}
                                                            </Link>
                                                        </td>
                                                        <td style={{ color: '#94a3b8', maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{quote.name}</td>
                                                        <td style={{ textAlign: 'right', fontWeight: 500, color: 'white' }}>{formatCurrency(quote.price)}</td>
                                                        <td style={{ textAlign: 'right', fontWeight: 500, color: change >= 0 ? '#22c55e' : '#ef4444' }}>{formatPercent(change)}</td>
                                                        <td style={{ textAlign: 'right', color: '#94a3b8' }}>{(quote.volume / 1e6).toFixed(2)}M</td>
                                                        <td style={{ textAlign: 'right' }}>
                                                            <button
                                                                onClick={() => handleRemoveTicker(quote.ticker)}
                                                                style={{ padding: '6px', background: 'transparent', border: 'none', cursor: 'pointer', color: '#94a3b8' }}
                                                            >
                                                                {Icons.x}
                                                            </button>
                                                        </td>
                                                    </tr>
                                                );
                                            })}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                        </div>
                    ) : (
                        <div className="card empty-state">
                            <div style={{ color: '#38bdf8', marginBottom: '12px' }}>{Icons.star}</div>
                            <div style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '8px' }}>Select or create a watchlist</div>
                            <button onClick={() => setShowModal(true)} className="btn btn-primary" style={{ marginTop: '16px' }}>
                                Create Watchlist
                            </button>
                        </div>
                    )}
                </div>
            </div>

            {/* Create Modal */}
            {showModal && (
                <div style={{ position: 'fixed', inset: 0, zIndex: 50, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)' }}>
                    <div className="card animate-fade-in" style={{ width: '100%', maxWidth: '400px' }}>
                        <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: '0 0 20px 0' }}>Create Watchlist</h2>
                        <form onSubmit={handleCreateWatchlist}>
                            <input
                                type="text"
                                value={newWatchlistName}
                                onChange={(e) => setNewWatchlistName(e.target.value)}
                                placeholder="Watchlist name"
                                className="input"
                                style={{ marginBottom: '20px' }}
                                autoFocus
                            />
                            <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end' }}>
                                <button type="button" onClick={() => setShowModal(false)} className="btn btn-secondary">Cancel</button>
                                <button type="submit" className="btn btn-primary">Create</button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}
