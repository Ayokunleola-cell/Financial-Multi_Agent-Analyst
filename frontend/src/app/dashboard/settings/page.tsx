'use client';

import { useState, useEffect, useRef } from 'react';
import { auth, users } from '@/lib/api';

// SVG Icons
const Icons = {
    user: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="7" r="4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    lock: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M7 11V7a5 5 0 0110 0v4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    bell: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M18 8A6 6 0 006 8c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 01-3.46 0" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    palette: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="13.5" cy="6.5" r=".5" fill="currentColor" />
            <circle cx="17.5" cy="10.5" r=".5" fill="currentColor" />
            <circle cx="8.5" cy="7.5" r=".5" fill="currentColor" />
            <circle cx="6.5" cy="12.5" r=".5" fill="currentColor" />
            <path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 011.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.555C21.965 6.012 17.461 2 12 2z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    shield: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    camera: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 19a2 2 0 01-2 2H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2z" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="13" r="4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M20 6L9 17l-5-5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    users: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alert: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 8v4M12 16h.01" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

type User = {
    id: number;
    email: string;
    full_name?: string;
    avatar_url?: string;
};

export default function SettingsPage() {
    const [user, setUser] = useState<User | null>(null);
    const [activeTab, setActiveTab] = useState('profile');
    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    // Form states
    const [profileForm, setProfileForm] = useState({
        full_name: '',
        email: '',
    });

    const [passwordForm, setPasswordForm] = useState({
        current_password: '',
        new_password: '',
        confirm_password: '',
    });

    const [notifications, setNotifications] = useState({
        email_alerts: true,
        price_alerts: true,
        weekly_digest: false,
        marketing: false,
    });

    const [preferences, setPreferences] = useState({
        theme: 'dark',
        default_ticker: 'AAPL',
        currency: 'USD',
    });

    // Team State
    const [teamMembers, setTeamMembers] = useState<any[]>([]);
    const [showInviteModal, setShowInviteModal] = useState(false);
    const [inviteForm, setInviteForm] = useState({ email: '', full_name: '', role: 'user' });
    const [inviteLoading, setInviteLoading] = useState(false);

    useEffect(() => {
        loadUser();
        // Load settings from localStorage
        const savedNotifications = localStorage.getItem('user_notifications');
        const savedPreferences = localStorage.getItem('user_preferences');
        if (savedNotifications) {
            setNotifications(JSON.parse(savedNotifications));
        }
        if (savedPreferences) {
            setPreferences(JSON.parse(savedPreferences));
        }
    }, []);

    // Auto-save notifications
    useEffect(() => {
        localStorage.setItem('user_notifications', JSON.stringify(notifications));
        window.dispatchEvent(new CustomEvent('settingsChanged', { detail: { notifications } }));
    }, [notifications]);

    // Auto-save preferences
    useEffect(() => {
        localStorage.setItem('user_preferences', JSON.stringify(preferences));
        window.dispatchEvent(new CustomEvent('settingsChanged', { detail: { preferences } }));
    }, [preferences]);

    const loadUser = async () => {
        try {
            const userData = await auth.me();
            // Check localStorage for avatar
            const savedAvatar = localStorage.getItem('user_avatar');
            if (savedAvatar) {
                (userData as { avatar_url?: string }).avatar_url = savedAvatar;
            }
            setUser(userData);
            setProfileForm({
                full_name: userData.full_name || '',
                email: userData.email || '',
            });
        } catch (error) {
            console.error('Failed to load user:', error);
        }
    };

    const loadTeamMembers = async () => {
        try {
            const response = await users.list();
            setTeamMembers(response.items);
        } catch (error) {
            console.error('Failed to load team:', error);
        }
    };

    useEffect(() => {
        if (activeTab === 'team') {
            loadTeamMembers();
        }
    }, [activeTab]);

    const handleInviteSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setInviteLoading(true);
        try {
            await users.invite(inviteForm);
            showMessage('success', 'User invited successfully');
            setShowInviteModal(false);
            setInviteForm({ email: '', full_name: '', role: 'user' });
            loadTeamMembers();
        } catch (error) {
            showMessage('error', 'Failed to invite user');
        } finally {
            setInviteLoading(false);
        }
    };

    const showMessage = (type: 'success' | 'error', text: string) => {
        setMessage({ type, text });
        setTimeout(() => setMessage(null), 3000);
    };

    const handleProfileUpdate = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        try {
            // API call would go here
            await new Promise(resolve => setTimeout(resolve, 500));
            showMessage('success', 'Profile updated successfully');
        } catch {
            showMessage('error', 'Failed to update profile');
        } finally {
            setLoading(false);
        }
    };

    const handlePasswordChange = async (e: React.FormEvent) => {
        e.preventDefault();

        if (passwordForm.new_password !== passwordForm.confirm_password) {
            showMessage('error', 'Passwords do not match');
            return;
        }

        if (passwordForm.new_password.length < 8) {
            showMessage('error', 'Password must be at least 8 characters');
            return;
        }

        setLoading(true);
        try {
            // API call would go here
            await new Promise(resolve => setTimeout(resolve, 500));
            showMessage('success', 'Password changed successfully');
            setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
        } catch {
            showMessage('error', 'Failed to change password');
        } finally {
            setLoading(false);
        }
    };

    const handleAvatarUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (file) {
            const reader = new FileReader();
            reader.onloadend = () => {
                const avatarUrl = reader.result as string;
                setUser(prev => prev ? { ...prev, avatar_url: avatarUrl } : null);
                // Save to localStorage
                localStorage.setItem('user_avatar', avatarUrl);
                // Dispatch event to notify sidebar
                window.dispatchEvent(new CustomEvent('avatarChanged', { detail: avatarUrl }));
                showMessage('success', 'Profile picture updated');
            };
            reader.readAsDataURL(file);
        }
    };

    const tabs = [
        { id: 'profile', name: 'Profile', icon: Icons.user },
        { id: 'team', name: 'Team Members', icon: Icons.users },
        { id: 'security', name: 'Security', icon: Icons.lock },
        { id: 'notifications', name: 'Notifications', icon: Icons.bell },
        { id: 'preferences', name: 'Preferences', icon: Icons.palette },
    ];

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ marginBottom: '32px' }}>
                <h1 style={{ fontSize: '20px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Settings</h1>
                <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Manage your account settings and preferences</p>
            </div>

            {/* Message Toast */}
            {message && (
                <div style={{
                    position: 'fixed',
                    top: '100px',
                    right: '32px',
                    padding: '12px 20px',
                    borderRadius: '10px',
                    background: message.type === 'success' ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                    border: `1px solid ${message.type === 'success' ? 'rgba(34, 197, 94, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
                    color: message.type === 'success' ? '#22c55e' : '#ef4444',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    fontSize: '13px',
                    fontWeight: 500,
                    zIndex: 100,
                }}>
                    {message.type === 'success' ? Icons.check : Icons.alert}
                    {message.text}
                </div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: '220px 1fr', gap: '24px' }}>
                {/* Sidebar Tabs */}
                <div className="card" style={{ padding: '12px', height: 'fit-content' }}>
                    {tabs.map(tab => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            style={{
                                width: '100%',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '10px',
                                padding: '10px 12px',
                                borderRadius: '8px',
                                border: 'none',
                                background: activeTab === tab.id ? 'rgba(56, 189, 248, 0.15)' : 'transparent',
                                color: activeTab === tab.id ? '#7dd3fc' : '#94a3b8',
                                fontSize: '13px',
                                fontWeight: 500,
                                cursor: 'pointer',
                                marginBottom: '4px',
                                textAlign: 'left',
                            }}
                        >
                            <span style={{ color: activeTab === tab.id ? '#38bdf8' : '#64748b' }}>{tab.icon}</span>
                            {tab.name}
                        </button>
                    ))}
                </div>

                {/* Content */}
                <div>
                    {/* Profile Tab */}
                    {activeTab === 'profile' && (
                        <div className="card">
                            <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'white', margin: '0 0 24px 0' }}>Profile Information</h2>

                            {/* Avatar */}
                            <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '32px' }}>
                                <div style={{ position: 'relative' }}>
                                    <div style={{
                                        width: '80px',
                                        height: '80px',
                                        borderRadius: '50%',
                                        background: user?.avatar_url ? `url(${user.avatar_url}) center/cover` : 'linear-gradient(135deg, #38bdf8, #0ea5e9)',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        fontSize: '28px',
                                        fontWeight: 700,
                                        color: '#000',
                                    }}>
                                        {!user?.avatar_url && (user?.full_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U')}
                                    </div>
                                    <button
                                        onClick={() => fileInputRef.current?.click()}
                                        style={{
                                            position: 'absolute',
                                            bottom: '0',
                                            right: '0',
                                            width: '28px',
                                            height: '28px',
                                            borderRadius: '50%',
                                            background: '#38bdf8',
                                            border: '2px solid #111',
                                            display: 'flex',
                                            alignItems: 'center',
                                            justifyContent: 'center',
                                            cursor: 'pointer',
                                            color: '#000',
                                        }}
                                    >
                                        {Icons.camera}
                                    </button>
                                    <input
                                        ref={fileInputRef}
                                        type="file"
                                        accept="image/*"
                                        onChange={handleAvatarUpload}
                                        style={{ display: 'none' }}
                                    />
                                </div>
                                <div>
                                    <div style={{ fontSize: '14px', fontWeight: 600, color: 'white' }}>{user?.full_name || 'User'}</div>
                                    <div style={{ fontSize: '12px', color: '#64748b' }}>{user?.email}</div>
                                    <button
                                        onClick={() => fileInputRef.current?.click()}
                                        className="btn btn-secondary btn-sm"
                                        style={{ marginTop: '8px' }}
                                    >
                                        Change Photo
                                    </button>
                                </div>
                            </div>

                            {/* Profile Form */}
                            <form onSubmit={handleProfileUpdate}>
                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '24px' }}>
                                    <div>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                            Full Name
                                        </label>
                                        <input
                                            type="text"
                                            value={profileForm.full_name}
                                            onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                                            className="input"
                                            placeholder="John Doe"
                                        />
                                    </div>
                                    <div>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                            Email Address
                                        </label>
                                        <input
                                            type="email"
                                            value={profileForm.email}
                                            onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })}
                                            className="input"
                                            placeholder="you@example.com"
                                        />
                                    </div>
                                </div>
                                <button type="submit" className="btn btn-primary" disabled={loading}>
                                    {loading ? 'Saving...' : 'Save Changes'}
                                </button>
                            </form>
                        </div>
                    )}

                    {/* Security Tab */}
                    {activeTab === 'security' && (
                        <div className="card">
                            <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'white', margin: '0 0 24px 0' }}>Change Password</h2>

                            <form onSubmit={handlePasswordChange}>
                                <div style={{ maxWidth: '400px' }}>
                                    <div style={{ marginBottom: '16px' }}>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                            Current Password
                                        </label>
                                        <input
                                            type="password"
                                            value={passwordForm.current_password}
                                            onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })}
                                            className="input"
                                            placeholder="••••••••"
                                            required
                                        />
                                    </div>
                                    <div style={{ marginBottom: '16px' }}>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                            New Password
                                        </label>
                                        <input
                                            type="password"
                                            value={passwordForm.new_password}
                                            onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                                            className="input"
                                            placeholder="••••••••"
                                            required
                                            minLength={8}
                                        />
                                        <p style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Must be at least 8 characters</p>
                                    </div>
                                    <div style={{ marginBottom: '24px' }}>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                            Confirm New Password
                                        </label>
                                        <input
                                            type="password"
                                            value={passwordForm.confirm_password}
                                            onChange={(e) => setPasswordForm({ ...passwordForm, confirm_password: e.target.value })}
                                            className="input"
                                            placeholder="••••••••"
                                            required
                                        />
                                    </div>
                                    <button type="submit" className="btn btn-primary" disabled={loading}>
                                        {loading ? 'Changing...' : 'Change Password'}
                                    </button>
                                </div>
                            </form>

                            <div className="divider" style={{ margin: '32px 0' }}></div>

                            {/* Two Factor Auth */}
                            <h3 style={{ fontSize: '14px', fontWeight: 600, color: 'white', margin: '0 0 16px 0' }}>Two-Factor Authentication</h3>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '16px', background: 'rgba(255,255,255,0.02)', borderRadius: '10px' }}>
                                <div>
                                    <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>Authenticator App</div>
                                    <div style={{ fontSize: '12px', color: '#64748b' }}>Add an extra layer of security</div>
                                </div>
                                <button className="btn btn-secondary btn-sm">Enable</button>
                            </div>
                        </div>
                    )}

                    {/* Notifications Tab */}
                    {activeTab === 'notifications' && (
                        <div className="card">
                            <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'white', margin: '0 0 24px 0' }}>Notification Preferences</h2>

                            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                                {[
                                    { key: 'email_alerts', title: 'Email Alerts', desc: 'Receive important alerts via email' },
                                    { key: 'price_alerts', title: 'Price Alerts', desc: 'Get notified when stocks hit target prices' },
                                    { key: 'weekly_digest', title: 'Weekly Digest', desc: 'Weekly summary of your portfolio' },
                                    { key: 'marketing', title: 'Marketing Emails', desc: 'News, updates, and promotions' },
                                ].map(item => (
                                    <div key={item.key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '16px', background: 'rgba(255,255,255,0.02)', borderRadius: '10px' }}>
                                        <div>
                                            <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>{item.title}</div>
                                            <div style={{ fontSize: '12px', color: '#64748b' }}>{item.desc}</div>
                                        </div>
                                        <label style={{ position: 'relative', display: 'inline-block', width: '44px', height: '24px' }}>
                                            <input
                                                type="checkbox"
                                                checked={notifications[item.key as keyof typeof notifications]}
                                                onChange={(e) => setNotifications({ ...notifications, [item.key]: e.target.checked })}
                                                style={{ opacity: 0, width: 0, height: 0 }}
                                            />
                                            <span style={{
                                                position: 'absolute',
                                                cursor: 'pointer',
                                                top: 0,
                                                left: 0,
                                                right: 0,
                                                bottom: 0,
                                                background: notifications[item.key as keyof typeof notifications] ? '#38bdf8' : 'rgba(255,255,255,0.1)',
                                                borderRadius: '24px',
                                                transition: '0.3s',
                                            }}>
                                                <span style={{
                                                    position: 'absolute',
                                                    content: '',
                                                    height: '18px',
                                                    width: '18px',
                                                    left: notifications[item.key as keyof typeof notifications] ? '23px' : '3px',
                                                    bottom: '3px',
                                                    background: 'white',
                                                    borderRadius: '50%',
                                                    transition: '0.3s',
                                                }}></span>
                                            </span>
                                        </label>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Preferences Tab */}
                    {activeTab === 'preferences' && (
                        <div className="card">
                            <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'white', margin: '0 0 24px 0' }}>App Preferences</h2>

                            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', maxWidth: '400px' }}>
                                <div>
                                    <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                        Theme
                                    </label>
                                    <select
                                        value={preferences.theme}
                                        onChange={(e) => setPreferences({ ...preferences, theme: e.target.value })}
                                        className="input"
                                        style={{ cursor: 'pointer', backgroundColor: '#111', color: 'white' }}
                                    >
                                        <option value="dark" style={{ backgroundColor: '#111', color: 'white' }}>Dark Mode</option>
                                        <option value="light" style={{ backgroundColor: '#111', color: 'white' }}>Light Mode</option>
                                        <option value="system" style={{ backgroundColor: '#111', color: 'white' }}>System Default</option>
                                    </select>
                                </div>

                                <div>
                                    <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                        Default Ticker
                                    </label>
                                    <input
                                        type="text"
                                        value={preferences.default_ticker}
                                        onChange={(e) => setPreferences({ ...preferences, default_ticker: e.target.value.toUpperCase() })}
                                        className="input"
                                        placeholder="AAPL"
                                    />
                                    <p style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Default stock to show on dashboard</p>
                                </div>

                                <div>
                                    <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>
                                        Currency
                                    </label>
                                    <select
                                        value={preferences.currency}
                                        onChange={(e) => setPreferences({ ...preferences, currency: e.target.value })}
                                        className="input"
                                        style={{ cursor: 'pointer', backgroundColor: '#111', color: 'white' }}
                                    >
                                        <option value="USD" style={{ backgroundColor: '#111', color: 'white' }}>USD ($)</option>
                                        <option value="EUR" style={{ backgroundColor: '#111', color: 'white' }}>EUR (€)</option>
                                        <option value="GBP" style={{ backgroundColor: '#111', color: 'white' }}>GBP (£)</option>
                                        <option value="JPY" style={{ backgroundColor: '#111', color: 'white' }}>JPY (¥)</option>
                                    </select>
                                </div>

                                <button
                                    className="btn btn-primary"
                                    style={{ marginTop: '8px' }}
                                    onClick={() => showMessage('success', 'Preferences saved!')}
                                >
                                    Save Preferences
                                </button>
                            </div>
                        </div>
                    )}
                    {/* Team Tab */}
                    {activeTab === 'team' && (
                        <div className="card">
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                                <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'white', margin: 0 }}>Team Members</h2>
                                <button onClick={() => setShowInviteModal(true)} className="btn btn-primary btn-sm">
                                    {Icons.user}
                                    Invite Member
                                </button>
                            </div>

                            <div className="scrollable-x">
                                <table className="data-table">
                                    <thead>
                                        <tr>
                                            <th>Name</th>
                                            <th>Email</th>
                                            <th>Role</th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {teamMembers.map(member => (
                                            <tr key={member.id}>
                                                <td style={{ fontWeight: 500, color: 'white' }}>{member.full_name || 'N/A'}</td>
                                                <td style={{ color: '#94a3b8' }}>{member.email}</td>
                                                <td>
                                                    <span style={{
                                                        background: member.role === 'admin' ? 'rgba(59, 130, 246, 0.2)' : 'rgba(148, 163, 184, 0.1)',
                                                        color: member.role === 'admin' ? '#60a5fa' : '#cbd5e1',
                                                        padding: '2px 8px',
                                                        borderRadius: '4px',
                                                        fontSize: '11px',
                                                        textTransform: 'capitalize'
                                                    }}>
                                                        {member.role}
                                                    </span>
                                                </td>
                                                <td>
                                                    <span style={{ color: member.is_active ? '#22c55e' : '#f59e0b', fontSize: '12px' }}>
                                                        {member.is_active ? 'Active' : 'Pending'}
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}

                    {/* Invite Modal */}
                    {showInviteModal && (
                        <div style={{ position: 'fixed', inset: 0, zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px', background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}>
                            <div className="glass-card animate-scale-in" style={{ width: '100%', maxWidth: '420px', background: '#0f172a', border: '1px solid #334155' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                                    <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'white' }}>Invite Team Member</h3>
                                    <button onClick={() => setShowInviteModal(false)} style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer' }}>✕</button>
                                </div>
                                <form onSubmit={handleInviteSubmit}>
                                    <div style={{ marginBottom: '16px' }}>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>Email Address</label>
                                        <input
                                            type="email"
                                            value={inviteForm.email}
                                            onChange={(e) => setInviteForm({ ...inviteForm, email: e.target.value })}
                                            className="input"
                                            placeholder="colleague@company.com"
                                            required
                                        />
                                    </div>
                                    <div style={{ marginBottom: '16px' }}>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>Full Name</label>
                                        <input
                                            type="text"
                                            value={inviteForm.full_name}
                                            onChange={(e) => setInviteForm({ ...inviteForm, full_name: e.target.value })}
                                            className="input"
                                            placeholder="Jane Doe"
                                            required
                                        />
                                    </div>
                                    <div style={{ marginBottom: '24px' }}>
                                        <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, color: '#94a3b8', marginBottom: '6px' }}>Role</label>
                                        <select
                                            value={inviteForm.role}
                                            onChange={(e) => setInviteForm({ ...inviteForm, role: e.target.value })}
                                            className="input"
                                        >
                                            <option value="user">User</option>
                                            <option value="manager">Manager</option>
                                            <option value="admin">Admin</option>
                                        </select>
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
                                        <button type="button" onClick={() => setShowInviteModal(false)} className="btn btn-secondary">Cancel</button>
                                        <button type="submit" className="btn btn-primary" disabled={inviteLoading}>
                                            {inviteLoading ? 'Sending...' : 'Send Invite'}
                                        </button>
                                    </div>
                                </form>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
