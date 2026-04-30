'use client';

interface BreadcrumbItem {
    label: string;
    href?: string;
}

interface BreadcrumbProps {
    items: BreadcrumbItem[];
}

export function Breadcrumb({ items }: BreadcrumbProps) {
    return (
        <nav style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px' }}>
            {items.map((item, index) => (
                <span key={item.label} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {index > 0 && (
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2">
                            <path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round" />
                        </svg>
                    )}
                    {item.href && index < items.length - 1 ? (
                        <a
                            href={item.href}
                            style={{
                                color: '#64748b',
                                textDecoration: 'none',
                                transition: 'color 0.2s'
                            }}
                            onMouseEnter={(e) => (e.currentTarget.style.color = '#38bdf8')}
                            onMouseLeave={(e) => (e.currentTarget.style.color = '#64748b')}
                        >
                            {item.label}
                        </a>
                    ) : (
                        <span style={{ color: index === items.length - 1 ? '#f8fafc' : '#64748b', fontWeight: index === items.length - 1 ? 500 : 400 }}>
                            {item.label}
                        </span>
                    )}
                </span>
            ))}
        </nav>
    );
}
