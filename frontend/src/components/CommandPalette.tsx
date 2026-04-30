'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';

interface SearchResult {
    type: 'page' | 'stock' | 'action';
    title: string;
    description?: string;
    href?: string;
    action?: () => void;
    icon: React.ReactNode;
}

const Icons = {
    search: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8" />
            <path d="M21 21l-4.35-4.35" strokeLinecap="round" />
        </svg>
    ),
    page: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M13 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V9z" />
            <path d="M13 2v7h7" />
        </svg>
    ),
    chart: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 6l-9.5 9.5-5-5L1 18" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    action: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
        </svg>
    ),
};

const defaultResults: SearchResult[] = [
    { type: 'page', title: 'Dashboard', description: 'Overview and metrics', href: '/dashboard', icon: Icons.page },
    { type: 'page', title: 'Analyze Stock', description: 'Technical & fundamental analysis', href: '/dashboard/analyze', icon: Icons.chart },
    { type: 'page', title: 'Watchlist', description: 'Track your favorite stocks', href: '/dashboard/watchlist', icon: Icons.page },
    { type: 'page', title: 'Reports', description: 'Generated analysis reports', href: '/dashboard/reports', icon: Icons.page },
    { type: 'page', title: 'Settings', description: 'Account and preferences', href: '/dashboard/settings', icon: Icons.page },
];

const popularStocks = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM'];

export function CommandPalette() {
    const [isOpen, setIsOpen] = useState(false);
    const [query, setQuery] = useState('');
    const [results, setResults] = useState<SearchResult[]>(defaultResults);
    const [selectedIndex, setSelectedIndex] = useState(0);
    const router = useRouter();

    // Keyboard shortcut to open
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
                e.preventDefault();
                setIsOpen(prev => !prev);
            }
            if (e.key === 'Escape') {
                setIsOpen(false);
            }
        };

        document.addEventListener('keydown', handleKeyDown);
        return () => document.removeEventListener('keydown', handleKeyDown);
    }, []);

    // Search logic
    useEffect(() => {
        if (!query) {
            setResults(defaultResults);
            return;
        }

        const filtered = defaultResults.filter(r =>
            r.title.toLowerCase().includes(query.toLowerCase()) ||
            r.description?.toLowerCase().includes(query.toLowerCase())
        );

        // Add stock suggestions if query looks like a ticker
        if (query.length >= 1 && query.length <= 5 && /^[A-Za-z]+$/.test(query)) {
            const matchingStocks = popularStocks.filter(s =>
                s.toLowerCase().startsWith(query.toLowerCase())
            );
            matchingStocks.forEach(ticker => {
                filtered.push({
                    type: 'stock',
                    title: `Analyze ${ticker}`,
                    description: `Get analysis for ${ticker}`,
                    href: `/dashboard/analyze?ticker=${ticker}`,
                    icon: Icons.chart
                });
            });
        }

        setResults(filtered);
        setSelectedIndex(0);
    }, [query]);

    const handleSelect = useCallback((result: SearchResult) => {
        if (result.href) {
            router.push(result.href);
        } else if (result.action) {
            result.action();
        }
        setIsOpen(false);
        setQuery('');
    }, [router]);

    // Keyboard navigation
    useEffect(() => {
        if (!isOpen) return;

        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'ArrowDown') {
                e.preventDefault();
                setSelectedIndex(prev => Math.min(prev + 1, results.length - 1));
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                setSelectedIndex(prev => Math.max(prev - 1, 0));
            } else if (e.key === 'Enter' && results[selectedIndex]) {
                e.preventDefault();
                handleSelect(results[selectedIndex]);
            }
        };

        document.addEventListener('keydown', handleKeyDown);
        return () => document.removeEventListener('keydown', handleKeyDown);
    }, [isOpen, results, selectedIndex, handleSelect]);

    if (!isOpen) return null;

    return (
        <>
            {/* Backdrop */}
            <div
                onClick={() => setIsOpen(false)}
                style={{
                    position: 'fixed',
                    inset: 0,
                    background: 'rgba(0,0,0,0.6)',
                    backdropFilter: 'blur(4px)',
                    zIndex: 9998
                }}
            />

            {/* Command Palette */}
            <div style={{
                position: 'fixed',
                top: '20%',
                left: '50%',
                transform: 'translateX(-50%)',
                width: '100%',
                maxWidth: '540px',
                background: '#1a1a1a',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '16px',
                boxShadow: '0 25px 50px -12px rgba(0,0,0,0.5)',
                zIndex: 9999,
                overflow: 'hidden'
            }}>
                {/* Search Input */}
                <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    padding: '16px 20px',
                    borderBottom: '1px solid rgba(255,255,255,0.1)'
                }}>
                    <span style={{ color: '#64748b' }}>{Icons.search}</span>
                    <input
                        autoFocus
                        value={query}
                        onChange={e => setQuery(e.target.value)}
                        placeholder="Search pages, stocks, or actions..."
                        style={{
                            flex: 1,
                            background: 'transparent',
                            border: 'none',
                            outline: 'none',
                            fontSize: '15px',
                            color: 'white'
                        }}
                    />
                    <kbd style={{
                        padding: '4px 8px',
                        background: 'rgba(255,255,255,0.1)',
                        borderRadius: '6px',
                        fontSize: '11px',
                        color: '#64748b'
                    }}>ESC</kbd>
                </div>

                {/* Results */}
                <div style={{ maxHeight: '320px', overflowY: 'auto', padding: '8px' }}>
                    {results.length === 0 ? (
                        <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>
                            No results found
                        </div>
                    ) : (
                        results.map((result, index) => (
                            <button
                                key={`${result.type}-${result.title}`}
                                onClick={() => handleSelect(result)}
                                style={{
                                    width: '100%',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '12px',
                                    padding: '12px 16px',
                                    borderRadius: '10px',
                                    border: 'none',
                                    background: index === selectedIndex ? 'rgba(56, 189, 248, 0.15)' : 'transparent',
                                    cursor: 'pointer',
                                    textAlign: 'left'
                                }}
                            >
                                <span style={{ color: index === selectedIndex ? '#38bdf8' : '#64748b' }}>
                                    {result.icon}
                                </span>
                                <div style={{ flex: 1 }}>
                                    <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>
                                        {result.title}
                                    </div>
                                    {result.description && (
                                        <div style={{ fontSize: '12px', color: '#64748b', marginTop: '2px' }}>
                                            {result.description}
                                        </div>
                                    )}
                                </div>
                                {index === selectedIndex && (
                                    <span style={{ fontSize: '11px', color: '#64748b' }}>Enter ↵</span>
                                )}
                            </button>
                        ))
                    )}
                </div>

                {/* Footer */}
                <div style={{
                    padding: '12px 16px',
                    borderTop: '1px solid rgba(255,255,255,0.1)',
                    display: 'flex',
                    gap: '16px',
                    fontSize: '11px',
                    color: '#64748b'
                }}>
                    <span>↑↓ Navigate</span>
                    <span>↵ Select</span>
                    <span>ESC Close</span>
                </div>
            </div>
        </>
    );
}
