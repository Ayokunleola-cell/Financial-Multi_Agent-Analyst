'use client';

interface SkeletonProps {
    width?: string | number;
    height?: string | number;
    borderRadius?: string;
    style?: React.CSSProperties;
}

export function Skeleton({ width = '100%', height = '20px', borderRadius = '8px', style }: SkeletonProps) {
    return (
        <div
            style={{
                width,
                height,
                borderRadius,
                background: 'linear-gradient(90deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.1) 50%, rgba(255,255,255,0.05) 100%)',
                backgroundSize: '200% 100%',
                animation: 'shimmer 1.5s infinite',
                ...style
            }}
        />
    );
}

export function CardSkeleton() {
    return (
        <div style={{
            padding: '24px',
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.06)',
            borderRadius: '12px'
        }}>
            <Skeleton height="16px" width="40%" style={{ marginBottom: '16px' }} />
            <Skeleton height="32px" width="60%" style={{ marginBottom: '12px' }} />
            <Skeleton height="14px" width="80%" />
        </div>
    );
}

export function TableRowSkeleton({ columns = 5 }: { columns?: number }) {
    return (
        <div style={{
            display: 'flex',
            gap: '16px',
            padding: '16px 0',
            borderBottom: '1px solid rgba(255,255,255,0.06)'
        }}>
            {Array.from({ length: columns }).map((_, i) => (
                <Skeleton
                    key={i}
                    height="14px"
                    width={i === 0 ? '30%' : '15%'}
                />
            ))}
        </div>
    );
}

export function ChartSkeleton() {
    return (
        <div style={{
            height: '300px',
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.06)',
            borderRadius: '12px',
            display: 'flex',
            alignItems: 'flex-end',
            justifyContent: 'space-around',
            padding: '24px'
        }}>
            {[40, 65, 45, 80, 55, 70, 50, 75, 60, 85].map((h, i) => (
                <Skeleton
                    key={i}
                    width="6%"
                    height={`${h}%`}
                    borderRadius="4px 4px 0 0"
                />
            ))}
        </div>
    );
}

export function ProfileSkeleton() {
    return (
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Skeleton width="40px" height="40px" borderRadius="50%" />
            <div style={{ flex: 1 }}>
                <Skeleton height="14px" width="120px" style={{ marginBottom: '8px' }} />
                <Skeleton height="12px" width="80px" />
            </div>
        </div>
    );
}
