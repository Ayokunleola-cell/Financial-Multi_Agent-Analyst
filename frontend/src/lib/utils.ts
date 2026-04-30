/**
 * Utility functions
 */

import { type ClassValue, clsx } from 'clsx';

// Combine class names
export function cn(...inputs: ClassValue[]) {
    return clsx(inputs);
}

// Format currency
export function formatCurrency(value: number, currency = 'USD'): string {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency,
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    }).format(value);
}

// Format large numbers
export function formatNumber(value: number): string {
    if (value >= 1e12) return `${(value / 1e12).toFixed(2)}T`;
    if (value >= 1e9) return `${(value / 1e9).toFixed(2)}B`;
    if (value >= 1e6) return `${(value / 1e6).toFixed(2)}M`;
    if (value >= 1e3) return `${(value / 1e3).toFixed(2)}K`;
    return value.toFixed(2);
}

// Format percentage
export function formatPercent(value: number): string {
    const sign = value >= 0 ? '+' : '';
    return `${sign}${value.toFixed(2)}%`;
}

// Format date
export function formatDate(date: string | Date): string {
    return new Intl.DateTimeFormat('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
    }).format(new Date(date));
}

// Format date with time
export function formatDateTime(date: string | Date): string {
    return new Intl.DateTimeFormat('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    }).format(new Date(date));
}

// Get color based on value (positive/negative)
export function getValueColor(value: number): string {
    if (value > 0) return 'text-emerald-400';
    if (value < 0) return 'text-red-400';
    return 'text-gray-400';
}

// Get background color based on value
export function getValueBgColor(value: number): string {
    if (value > 0) return 'bg-emerald-500/20';
    if (value < 0) return 'bg-red-500/20';
    return 'bg-gray-500/20';
}

// Get signal color
export function getSignalColor(signal: string): string {
    const colors: Record<string, string> = {
        strong_buy: 'text-emerald-400',
        buy: 'text-green-400',
        hold: 'text-yellow-400',
        sell: 'text-orange-400',
        strong_sell: 'text-red-400',
    };
    return colors[signal.toLowerCase()] || 'text-gray-400';
}

// Get sentiment color
export function getSentimentColor(label: string): string {
    const colors: Record<string, string> = {
        bullish: 'text-emerald-400',
        positive: 'text-emerald-400',
        neutral: 'text-yellow-400',
        bearish: 'text-red-400',
        negative: 'text-red-400',
    };
    return colors[label.toLowerCase()] || 'text-gray-400';
}

// Get risk color
export function getRiskColor(level: string): string {
    const colors: Record<string, string> = {
        low: 'text-emerald-400',
        medium: 'text-yellow-400',
        high: 'text-red-400',
    };
    return colors[level.toLowerCase()] || 'text-gray-400';
}

// Truncate text
export function truncate(text: string, length: number): string {
    if (text.length <= length) return text;
    return `${text.slice(0, length)}...`;
}

// Debounce function
export function debounce<T extends (...args: any[]) => any>(
    func: T,
    wait: number
): (...args: Parameters<T>) => void {
    let timeout: NodeJS.Timeout;
    return (...args: Parameters<T>) => {
        clearTimeout(timeout);
        timeout = setTimeout(() => func(...args), wait);
    };
}

// Calculate change percentage
export function calculateChange(current: number, previous: number): number {
    if (previous === 0) return 0;
    return ((current - previous) / previous) * 100;
}
