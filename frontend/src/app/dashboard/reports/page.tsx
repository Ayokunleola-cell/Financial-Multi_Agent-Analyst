'use client';

import Link from 'next/link';

// SVG Icons
const Icons = {
    plus: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 5v14M5 12h14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    chart: (
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M18 20V10M12 20V4M6 20v-6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendUp: (
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M23 6l-9.5 9.5-5-5L1 18" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M17 6h6v6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    shield: (
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    filePdf: (
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M14 2v6h6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    globe: (
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    download: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

const reportTypes = [
    { icon: Icons.chart, title: 'Stock Analysis', desc: 'Comprehensive single stock report', color: '#38bdf8' },
    { icon: Icons.trendUp, title: 'Comparison Report', desc: 'Side-by-side multi-stock comparison', color: '#0ea5e9' },
    { icon: Icons.shield, title: 'Risk Report', desc: 'Portfolio risk analysis with VaR', color: '#f59e0b' },
];

const reports = [
    { id: 1, title: 'Apple Inc. Analysis Report', ticker: 'AAPL', type: 'Comprehensive', date: '2026-01-15', format: 'PDF' },
    { id: 2, title: 'Tech Sector Comparison', ticker: 'Multiple', type: 'Comparison', date: '2026-01-14', format: 'HTML' },
    { id: 3, title: 'Microsoft Quarterly Review', ticker: 'MSFT', type: 'Earnings', date: '2026-01-12', format: 'PDF' },
    { id: 4, title: 'Portfolio Risk Assessment', ticker: 'Portfolio', type: 'Risk', date: '2026-01-10', format: 'PDF' },
];

export default function ReportsPage() {
    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Reports</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Generated financial reports and analyses</p>
                </div>
                <Link href="/dashboard/analyze" className="btn btn-primary">
                    {Icons.plus}
                    Generate Report
                </Link>
            </div>

            {/* Report Types */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px', marginBottom: '32px' }}>
                {reportTypes.map((type, i) => (
                    <div key={i} className="card card-hover" style={{ cursor: 'pointer' }}>
                        <div style={{
                            width: '48px',
                            height: '48px',
                            borderRadius: '12px',
                            background: `${type.color}20`,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            marginBottom: '16px',
                            color: type.color
                        }}>
                            {type.icon}
                        </div>
                        <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: '0 0 6px 0' }}>{type.title}</h3>
                        <p style={{ fontSize: '13px', color: '#64748b', margin: 0 }}>{type.desc}</p>
                    </div>
                ))}
            </div>

            {/* Recent Reports */}
            <div className="card" style={{ padding: 0 }}>
                <div style={{ padding: '20px 24px', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                    <h2 style={{ fontSize: '13px', fontWeight: 600, color: 'white', margin: 0 }}>Recent Reports</h2>
                </div>

                <div>
                    {reports.map(report => (
                        <div key={report.id} style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            padding: '16px 24px',
                            borderBottom: '1px solid rgba(255,255,255,0.04)'
                        }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                                <div style={{
                                    width: '44px',
                                    height: '44px',
                                    borderRadius: '10px',
                                    background: 'rgba(56, 189, 248, 0.15)',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    color: '#38bdf8'
                                }}>
                                    {report.format === 'PDF' ? Icons.filePdf : Icons.globe}
                                </div>
                                <div>
                                    <div style={{ fontSize: '13px', fontWeight: 500, color: 'white' }}>{report.title}</div>
                                    <div style={{ fontSize: '13px', color: '#64748b' }}>{report.ticker} • {report.type} • {report.date}</div>
                                </div>
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                <span className="badge badge-info">{report.format}</span>
                                <button className="btn btn-ghost btn-sm" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                                    {Icons.download} Download
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
