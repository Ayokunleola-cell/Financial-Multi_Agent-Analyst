'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { auth, getToken } from '@/lib/api';

// SVG Icons
const Icons = {
    logo: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    bot: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2a2 2 0 012 2v2a2 2 0 01-2 2 2 2 0 01-2-2V4a2 2 0 012-2z" />
            <path d="M12 22a2 2 0 012-2v-2a2 2 0 01-2-2 2 2 0 01-2 2v2a2 2 0 012 2z" />
            <path d="M2 12a2 2 0 012-2h2a2 2 0 012 2 2 2 0 01-2 2H4a2 2 0 01-2-2z" />
            <path d="M22 12a2 2 0 01-2-2h-2a2 2 0 01-2 2 2 2 0 012 2h2a2 2 0 012-2z" />
            <rect x="8" y="8" width="8" height="8" rx="2" />
        </svg>
    ),
    dashboard: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="3" y="3" width="7" height="7" rx="1" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="14" y="3" width="7" height="7" rx="1" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="3" y="14" width="7" height="7" rx="1" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="14" y="14" width="7" height="7" rx="1" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    analyze: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="11" cy="11" r="8" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M21 21l-4.35-4.35" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    watchlist: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    reports: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    history: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 6v6l4 2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    logout: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    bell: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M18 8A6 6 0 006 8c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 01-3.46 0" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    search: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="8" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M21 21l-4.35-4.35" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    settings: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="3" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 010 2.83 2 2 0 01-2.83 0l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-2 2 2 2 0 01-2-2v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83 0 2 2 0 010-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 01-2-2 2 2 0 012-2h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 010-2.83 2 2 0 012.83 0l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 012-2 2 2 0 012 2v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 0 2 2 0 010 2.83l-.06.06a1.65 1.65 0 00-.33 1.82V9a1.65 1.65 0 001.51 1H21a2 2 0 012 2 2 2 0 01-2 2h-.09a1.65 1.65 0 00-1.51 1z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

// Stage 2 Icons
const Stage2Icons = {
    review: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M9 11l3 3L22 4" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    invoices: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M14 2v6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 18v-6M9 15l3 3 3-3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    expenses: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="2" y="5" width="20" height="14" rx="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M2 10h20" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    documents: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M4 4v16a2 2 0 002 2h12a2 2 0 002-2V8.342a2 2 0 00-.602-1.43l-4.44-4.342A2 2 0 0013.56 2H6a2 2 0 00-2 2z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M14 2v6h6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    integrations: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="12" r="3" />
        </svg>
    ),
    search: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="11" cy="11" r="8" />
            <path d="M21 21l-4.35-4.35" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    executive: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M3 3v18h18" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M7 16l4-4 4 4 6-6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    audit: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

// Stage 5 Additional Icons
const Stage5Icons = {
    sales: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2v20M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    market: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

const navItems = [
    { name: 'Dashboard', href: '/dashboard', icon: Icons.dashboard },
    { name: 'Analyst', href: '/dashboard/chat', icon: Icons.bot },
    { name: 'Analyze', href: '/dashboard/analyze', icon: Icons.analyze },
    { name: 'Watchlist', href: '/dashboard/watchlist', icon: Icons.watchlist },
    { name: 'Reports', href: '/dashboard/reports', icon: Icons.reports },
    { name: 'History', href: '/dashboard/history', icon: Icons.history },
    // Stage 2: Financial Operations
    { name: 'Agents', href: '/dashboard/agents', icon: Icons.bot },
    { name: 'Review Queue', href: '/dashboard/review', icon: Stage2Icons.review, badge: true },
    { name: 'Invoices', href: '/dashboard/invoices', icon: Stage2Icons.invoices },
    { name: 'Expenses', href: '/dashboard/expenses', icon: Stage2Icons.expenses },
    { name: 'Documents', href: '/dashboard/documents', icon: Stage2Icons.documents },
    // Stage 3: Data Integration Hub
    { name: 'Integrations', href: '/dashboard/integrations', icon: Stage2Icons.integrations },
    // Stage 4: Vector Search & Semantic Layer
    { name: 'Search', href: '/dashboard/search', icon: Stage2Icons.search },
    // Stage 5: Advanced Agents
    { name: 'Executive', href: '/dashboard/executive', icon: Stage2Icons.executive },
    { name: 'Audit', href: '/dashboard/audit', icon: Stage2Icons.audit },
    { name: 'Sales', href: '/dashboard/sales', icon: Stage5Icons.sales },
    { name: 'Market', href: '/dashboard/market', icon: Stage5Icons.market },
    // Settings
    { name: 'Settings', href: '/dashboard/settings', icon: Icons.settings },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
    const pathname = usePathname();
    const router = useRouter();
    const [user, setUser] = useState<{ email: string; full_name?: string; avatar_url?: string } | null>(null);
    const [theme, setTheme] = useState('dark');
    const [isCollapsed, setIsCollapsed] = useState(false);
    const [showUserMenu, setShowUserMenu] = useState(false);
    const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

    useEffect(() => {
        const token = getToken();
        if (!token) {
            router.push('/login');
            return;
        }
        auth.me().then((userData) => {
            const savedAvatar = localStorage.getItem('user_avatar');
            if (savedAvatar) {
                (userData as { avatar_url?: string }).avatar_url = savedAvatar;
            }
            setUser(userData);
        }).catch(() => router.push('/login'));

        // Load and apply theme
        const savedPreferences = localStorage.getItem('user_preferences');
        if (savedPreferences) {
            const prefs = JSON.parse(savedPreferences);
            setTheme(prefs.theme || 'dark');
            applyTheme(prefs.theme || 'dark');
        }

        const handleAvatarChange = (e: CustomEvent) => {
            setUser(prev => prev ? { ...prev, avatar_url: e.detail } : null);
        };

        const handleSettingsChange = (e: CustomEvent) => {
            if (e.detail?.preferences?.theme) {
                setTheme(e.detail.preferences.theme);
                applyTheme(e.detail.preferences.theme);
            }
        };

        window.addEventListener('avatarChanged', handleAvatarChange as EventListener);
        window.addEventListener('settingsChanged', handleSettingsChange as EventListener);

        return () => {
            window.removeEventListener('avatarChanged', handleAvatarChange as EventListener);
            window.removeEventListener('settingsChanged', handleSettingsChange as EventListener);
        };
    }, [router]);

    const applyTheme = (themeName: string) => {
        document.body.classList.remove('theme-light', 'theme-dark');
        if (themeName === 'light') {
            document.body.classList.add('theme-light');
        } else if (themeName === 'system') {
            const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
            if (!prefersDark) {
                document.body.classList.add('theme-light');
            }
        }
    };

    const handleLogout = () => {
        auth.logout();
        router.push('/login');
    };

    const bgColor = theme === 'light' ? 'var(--color-bg)' : 'var(--color-bg)';
    const sidebarBg = theme === 'light' ? 'var(--color-bg-card)' : 'var(--color-bg-secondary)';
    const textColor = theme === 'light' ? 'var(--color-text)' : 'var(--color-text)';
    const textMuted = theme === 'light' ? 'var(--color-text-muted)' : 'var(--color-text-muted)';
    const borderColor = theme === 'light' ? 'var(--color-border)' : 'var(--color-border)';
    const cardBg = theme === 'light' ? 'var(--color-bg-card)' : 'var(--color-bg-card)';

    return (
        <div style={{ display: 'flex', minHeight: '100vh', background: bgColor }}>
            {/* Mobile Overlay */}
            {isMobileMenuOpen && (
                <div
                    onClick={() => setIsMobileMenuOpen(false)}
                    style={{
                        position: 'fixed',
                        inset: 0,
                        background: 'rgba(0,0,0,0.6)',
                        zIndex: 35,
                        display: 'none'
                    }}
                    className="mobile-overlay"
                />
            )}

            {/* Sidebar */}
            <aside
                className={`sidebar ${isMobileMenuOpen ? 'mobile-open' : ''}`}
                style={{
                    width: isCollapsed ? '70px' : '260px',
                    background: sidebarBg,
                    borderRight: theme === 'light' ? '1px solid rgba(0,0,0,0.1)' : '1px solid rgba(255,255,255,0.06)',
                    display: 'flex',
                    flexDirection: 'column',
                    position: 'fixed',
                    top: 0,
                    left: isMobileMenuOpen ? 0 : undefined,
                    bottom: 0,
                    zIndex: 40,
                    transition: 'width 0.3s ease, transform 0.3s ease'
                }}>
                {/* Logo Header */}
                <div style={{ padding: '10px 16px', borderBottom: `1px solid ${borderColor}`, display: 'flex', alignItems: 'center', justifyContent: isCollapsed ? 'center' : 'space-between', height: '58px' }}>
                    {!isCollapsed && (
                        <Link href="/dashboard" style={{ display: 'flex', alignItems: 'center', gap: '10px', textDecoration: 'none' }}>
                            <img
                                src="/logo.png"
                                alt="Stoicism Logo"
                                style={{
                                    width: '36px',
                                    height: '36px',
                                    borderRadius: '8px',
                                    objectFit: 'contain'
                                }}
                            />
                            <div>
                                <div style={{ fontSize: '14px', fontWeight: 700, color: 'white' }}>Stoicism</div>
                            </div>
                        </Link>
                    )}
                    <button
                        onClick={() => setIsCollapsed(!isCollapsed)}
                        style={{
                            background: 'transparent',
                            border: 'none',
                            cursor: 'pointer',
                            padding: '6px',
                            borderRadius: '6px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: textMuted
                        }}
                    >
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            {isCollapsed ? (
                                <path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round" />
                            ) : (
                                <path d="M15 18l-6-6 6-6" strokeLinecap="round" strokeLinejoin="round" />
                            )}
                        </svg>
                    </button>
                </div>

                {/* Navigation */}
                <nav style={{ flex: 1, padding: isCollapsed ? '8px' : '16px', overflowY: 'auto' }}>
                    {navItems.map((item) => {
                        const isActive = pathname === item.href;
                        return (
                            <Link
                                key={item.name}
                                href={item.href}
                                title={isCollapsed ? item.name : undefined}
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: isCollapsed ? 'center' : 'flex-start',
                                    gap: '12px',
                                    padding: isCollapsed ? '12px' : '12px 14px',
                                    borderRadius: '10px',
                                    marginBottom: '4px',
                                    textDecoration: 'none',
                                    fontSize: '12px',
                                    fontWeight: 500,
                                    color: isActive ? '#0ea5e9' : textMuted,
                                    background: isActive ? 'rgba(14, 165, 233, 0.12)' : 'transparent',
                                    transition: 'all 0.2s'
                                }}
                            >
                                <span style={{ color: isActive ? '#0ea5e9' : textMuted }}>{item.icon}</span>
                                {!isCollapsed && item.name}
                            </Link>
                        );
                    })}
                </nav>

                {/* User Section */}
                <div style={{ padding: isCollapsed ? '8px' : '12px', borderTop: `1px solid ${borderColor}`, position: 'relative' }}>
                    <button
                        onClick={() => setShowUserMenu(!showUserMenu)}
                        style={{
                            width: '100%',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: isCollapsed ? 'center' : 'flex-start',
                            padding: isCollapsed ? '8px' : '12px',
                            borderRadius: '10px',
                            border: isCollapsed ? 'none' : `1px solid ${borderColor}`,
                            background: isCollapsed ? 'transparent' : cardBg,
                            cursor: 'pointer',
                            textAlign: 'left'
                        }}
                    >
                        <div style={{
                            width: isCollapsed ? '36px' : '32px',
                            height: isCollapsed ? '36px' : '32px',
                            borderRadius: '50%',
                            background: 'linear-gradient(135deg, #38bdf8, #0ea5e9)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: '#000',
                            fontWeight: 600,
                            fontSize: isCollapsed ? '14px' : '12px',
                            overflow: 'hidden',
                            flexShrink: 0
                        }}>
                            {user?.avatar_url ? (
                                <img
                                    src={user.avatar_url}
                                    alt="Profile"
                                    style={{
                                        width: '100%',
                                        height: '100%',
                                        objectFit: 'cover',
                                        objectPosition: 'center'
                                    }}
                                />
                            ) : (
                                user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'
                            )}
                        </div>
                        {!isCollapsed && (
                            <div style={{ flex: 1, minWidth: 0, marginLeft: '10px' }}>
                                <div style={{ fontSize: '12px', fontWeight: 500, color: textColor, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                    {user?.full_name || 'User'}
                                </div>
                                <div style={{ fontSize: '10px', color: textMuted, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                    {user?.email || ''}
                                </div>
                            </div>
                        )}
                    </button>

                    {/* Popup Menu */}
                    {showUserMenu && (
                        <div style={{
                            position: 'absolute',
                            bottom: '100%',
                            left: isCollapsed ? '70px' : '12px',
                            right: isCollapsed ? 'auto' : '12px',
                            marginBottom: '8px',
                            width: isCollapsed ? '220px' : 'auto',
                            background: '#2a2a2a',
                            border: '1px solid rgba(255,255,255,0.1)',
                            borderRadius: '12px',
                            padding: '8px',
                            boxShadow: '0 10px 40px rgba(0,0,0,0.5)',
                            zIndex: 100
                        }}>
                            <div style={{ padding: '12px', borderBottom: '1px solid rgba(255,255,255,0.1)', marginBottom: '8px' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                                    <div style={{
                                        width: '40px',
                                        height: '40px',
                                        borderRadius: '50%',
                                        background: 'linear-gradient(135deg, #38bdf8, #0ea5e9)',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        color: '#000',
                                        fontWeight: 600,
                                        fontSize: '16px',
                                        overflow: 'hidden'
                                    }}>
                                        {user?.avatar_url ? (
                                            <img src={user.avatar_url} alt="Profile" style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                                        ) : (
                                            user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'
                                        )}
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '13px', fontWeight: 600, color: 'white' }}>{user?.full_name || 'User'}</div>
                                        <div style={{ fontSize: '11px', color: '#71717a' }}>{user?.email || ''}</div>
                                    </div>
                                </div>
                            </div>

                            <Link
                                href="/dashboard/settings"
                                onClick={() => setShowUserMenu(false)}
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '10px',
                                    padding: '10px 12px',
                                    borderRadius: '8px',
                                    textDecoration: 'none',
                                    color: '#a1a1aa',
                                    fontSize: '13px'
                                }}
                            >
                                {Icons.settings}
                                Settings
                            </Link>

                            <button
                                onClick={() => { setShowUserMenu(false); handleLogout(); }}
                                style={{
                                    width: '100%',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '10px',
                                    padding: '10px 12px',
                                    borderRadius: '8px',
                                    border: 'none',
                                    background: 'transparent',
                                    color: '#a1a1aa',
                                    fontSize: '13px',
                                    cursor: 'pointer',
                                    textAlign: 'left'
                                }}
                            >
                                {Icons.logout}
                                Log out
                            </button>
                        </div>
                    )}
                </div>
            </aside>

            {/* Main Content */}
            <div style={{ flex: 1, marginLeft: isCollapsed ? '70px' : '260px', display: 'flex', flexDirection: 'column', minHeight: '100vh', transition: 'margin-left 0.3s ease' }}>
                {/* Top Bar */}
                <header style={{
                    position: 'sticky',
                    top: 0,
                    zIndex: 20,
                    background: theme === 'light' ? 'rgba(248, 250, 252, 0.95)' : 'rgba(48, 48, 48, 0.95)',
                    backdropFilter: 'blur(12px)',
                    borderBottom: `1px solid ${borderColor}`,
                    padding: '12px 24px'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        {/* Mobile Menu Button */}
                        <button
                            onClick={() => setIsMobileMenuOpen(true)}
                            className="mobile-menu-btn"
                            style={{
                                display: 'none',
                                background: 'transparent',
                                border: 'none',
                                cursor: 'pointer',
                                padding: '8px',
                                color: textMuted,
                                marginRight: '12px'
                            }}
                        >
                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                <path d="M4 6h16M4 12h16M4 18h16" strokeLinecap="round" strokeLinejoin="round" />
                            </svg>
                        </button>

                        {/* Search */}
                        <div style={{ flex: 1, maxWidth: '400px', position: 'relative' }}>
                            <span style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: '#64748b' }}>
                                {Icons.search}
                            </span>
                            <input
                                type="text"
                                placeholder="Search stocks, analyze markets..."
                                className="input"
                                style={{ fontSize: '12px', padding: '8px 70px 8px 36px' }}
                                onFocus={(e) => {
                                    e.target.blur();
                                    // Trigger command palette
                                    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', metaKey: true }));
                                }}
                            />
                            <kbd style={{
                                position: 'absolute',
                                right: '12px',
                                top: '50%',
                                transform: 'translateY(-50%)',
                                padding: '2px 6px',
                                background: 'rgba(255,255,255,0.1)',
                                borderRadius: '4px',
                                fontSize: '10px',
                                color: '#64748b'
                            }}>⌘K</kbd>
                        </div>

                        {/* Actions */}
                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                            <button style={{
                                width: '32px',
                                height: '32px',
                                borderRadius: '10px',
                                border: '1px solid rgba(255,255,255,0.08)',
                                background: 'rgba(255,255,255,0.04)',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                cursor: 'pointer',
                                position: 'relative',
                                color: '#94a3b8'
                            }}>
                                {Icons.bell}
                                <span style={{ position: 'absolute', top: '8px', right: '8px', width: '8px', height: '8px', background: '#ef4444', borderRadius: '50%' }}></span>
                            </button>
                        </div>
                    </div>
                </header>

                {/* Page Content */}
                <main style={{ flex: 1, padding: '32px' }}>
                    {children}
                </main>
            </div>
        </div>
    );
}
