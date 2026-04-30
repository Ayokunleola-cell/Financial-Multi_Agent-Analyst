'use client';

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import Link from 'next/link';
import { getToken } from '@/lib/api';

// Types
interface AgentPricing {
    model: string;
    price: number;
    currency: string;
    billing_period: string;
    trial_days: number;
}

interface MarketplaceAgent {
    id: string;
    name: string;
    description: string;
    contributor_name: string;
    category: string;
    icon: string;
    color: string;
    pricing: AgentPricing;
    downloads: number;
    avg_rating: number;
    review_count: number;
    featured: boolean;
    verified: boolean;
}

// Helper functions
function formatPrice(pricing: AgentPricing): string {
    if (pricing.model === 'free') return 'Free';
    if (pricing.model === 'usage_based') return `$${pricing.price} ${pricing.billing_period}`;
    if (pricing.model === 'one_time') return `$${pricing.price} one-time`;
    return `$${pricing.price}/${pricing.billing_period}`;
}

function formatDownloads(downloads: number): string {
    if (downloads >= 1000) return `${(downloads / 1000).toFixed(1)}k`;
    return downloads.toString();
}

// Agent Card Component
function AgentCard({ agent }: { agent: MarketplaceAgent }) {
    return (
        <Link href={`/dashboard/marketplace/${agent.id}`}>
            <div className="bg-gray-900/50 rounded-2xl border border-white/10 p-6 hover:border-purple-500/50 transition-all cursor-pointer group">
                {/* Header */}
                <div className="flex items-start gap-4 mb-4">
                    <div
                        className="w-14 h-14 rounded-xl flex items-center justify-center text-2xl"
                        style={{ backgroundColor: `${agent.color}20` }}
                    >
                        {agent.icon}
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                            <h3 className="font-semibold text-white truncate group-hover:text-purple-400 transition-colors">
                                {agent.name}
                            </h3>
                            {agent.verified && (
                                <span title="Verified" className="text-blue-400">✓</span>
                            )}
                            {agent.featured && (
                                <span className="px-2 py-0.5 bg-purple-500/20 text-purple-400 text-xs rounded-full">
                                    Featured
                                </span>
                            )}
                        </div>
                        <p className="text-sm text-gray-500">by {agent.contributor_name || 'Unknown'}</p>
                    </div>
                </div>

                {/* Description */}
                <p className="text-sm text-gray-400 mb-4 line-clamp-2">
                    {agent.description}
                </p>

                {/* Stats */}
                <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-4">
                        <div className="flex items-center gap-1">
                            <span className="text-yellow-400">★</span>
                            <span className="text-white font-medium">{agent.avg_rating?.toFixed(1) || '0.0'}</span>
                            <span className="text-gray-500">({agent.review_count || 0})</span>
                        </div>
                        <span className="text-gray-500">
                            {formatDownloads(agent.downloads || 0)} installs
                        </span>
                    </div>
                    <span className={`font-medium ${agent.pricing?.model === 'free' ? 'text-green-400' : 'text-purple-400'}`}>
                        {agent.pricing ? formatPrice(agent.pricing) : 'Free'}
                    </span>
                </div>
            </div>
        </Link>
    );
}

// Featured Banner
function FeaturedBanner({ agent }: { agent: MarketplaceAgent }) {
    return (
        <div
            className="relative rounded-2xl overflow-hidden p-8"
            style={{ background: `linear-gradient(135deg, ${agent.color}30, ${agent.color}10)` }}
        >
            <div className="absolute top-0 right-0 w-64 h-64 opacity-10" style={{ fontSize: '200px' }}>
                {agent.icon}
            </div>

            <div className="relative">
                <div className="flex items-center gap-3 mb-2">
                    <span className="px-3 py-1 bg-yellow-500/20 text-yellow-400 text-sm font-medium rounded-full">
                        ⭐ Featured
                    </span>
                    {agent.verified && (
                        <span className="px-3 py-1 bg-blue-500/20 text-blue-400 text-sm font-medium rounded-full">
                            ✓ Verified
                        </span>
                    )}
                </div>

                <h2 className="text-3xl font-bold text-white mb-2">{agent.name}</h2>
                <p className="text-gray-300 mb-4 max-w-xl">{agent.description}</p>

                <div className="flex items-center gap-6 mb-6">
                    <div className="flex items-center gap-2">
                        <span className="text-yellow-400 text-xl">★</span>
                        <span className="text-white text-lg font-semibold">{agent.avg_rating?.toFixed(1) || '0.0'}</span>
                        <span className="text-gray-400">({agent.review_count || 0} reviews)</span>
                    </div>
                    <span className="text-gray-400">|</span>
                    <span className="text-gray-300">{formatDownloads(agent.downloads || 0)} installs</span>
                    <span className="text-gray-400">|</span>
                    <span className="text-gray-300">by {agent.contributor_name || 'Unknown'}</span>
                </div>

                <div className="flex items-center gap-4">
                    <Link
                        href={`/dashboard/marketplace/${agent.id}`}
                        className="px-6 py-3 bg-white text-gray-900 font-semibold rounded-lg hover:bg-gray-100 transition-colors"
                    >
                        View Details
                    </Link>
                    <button className="px-6 py-3 bg-white/10 text-white font-semibold rounded-lg hover:bg-white/20 transition-colors">
                        Install Now - {agent.pricing ? formatPrice(agent.pricing) : 'Free'}
                    </button>
                </div>
            </div>
        </div>
    );
}

// Main Marketplace Page
export default function MarketplacePage() {
    const [selectedCategory, setSelectedCategory] = useState('all');
    const [searchQuery, setSearchQuery] = useState('');
    const [sortBy, setSortBy] = useState<'downloads' | 'rating' | 'newest'>('downloads');
    const [priceFilter, setPriceFilter] = useState<'all' | 'free' | 'paid'>('all');

    // API Data state
    const [agents, setAgents] = useState<MarketplaceAgent[]>([]);
    const [categories, setCategories] = useState<{ id: string, name: string, count: number }[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    const fetchData = useCallback(async () => {
        setIsLoading(true);
        try {
            const token = getToken();
            const headers: any = {};
            if (token) headers['Authorization'] = `Bearer ${token}`;

            // We fetch all agents initially and filter client-side for better UX in this template,
            // or we could construct query params. Let's fetch with default params.
            // Backend supports filtering too, but here we are replicating the client-side filter behavior
            // to match the previous interaction style, but loaded from DB.
            // Actually, fetching all agents might be heavy. Let's use backend filters if we can,
            // but the UI has client-side state for categories to show counts.

            // 1. Fetch Categories
            const catRes = await fetch('/api/v1/marketplace/categories', { headers });
            let catsData = [];
            if (catRes.ok) {
                const data = await catRes.json();
                catsData = data.categories || [];
                // data is {categories: [...]}? NO, Step 3749 line 186 returns {"categories": categories}
                // categories structure? Step 3749 line 184 get_categories().

                // Add "All" category
                const totalCount = catsData.reduce((acc: number, c: any) => acc + c.count, 0);
                setCategories([
                    { id: 'all', name: 'All Categories', count: totalCount },
                    ...catsData.map((c: any) => ({
                        id: c.id,
                        name: c.name || c.id.charAt(0).toUpperCase() + c.id.slice(1),
                        count: c.count
                    }))
                ]);
            }

            // 2. Fetch Agents
            // To get all for client-side filtering we might need a large page size
            const agentsRes = await fetch('/api/v1/marketplace/agents?page_size=100', { headers });
            if (agentsRes.ok) {
                const data = await agentsRes.json();
                setAgents(data.agents || []);
            }

        } catch (error) {
            console.error('Failed to fetch marketplace data', error);
        } finally {
            setIsLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchData();
    }, [fetchData]);

    // Filter and sort agents client-side for responsiveness on this page
    const filteredAgents = useMemo(() => {
        let result = agents.filter(agent => {
            // Category filter
            if (selectedCategory !== 'all' && agent.category !== selectedCategory) {
                return false;
            }

            // Search filter
            if (searchQuery) {
                const query = searchQuery.toLowerCase();
                if (!agent.name.toLowerCase().includes(query) &&
                    !agent.description.toLowerCase().includes(query)) {
                    return false;
                }
            }

            // Price filter
            if (priceFilter === 'free' && agent.pricing?.model !== 'free') {
                return false;
            }
            if (priceFilter === 'paid' && agent.pricing?.model === 'free') {
                return false;
            }

            return true;
        });

        // Sort
        result.sort((a, b) => {
            if (sortBy === 'downloads') return (b.downloads || 0) - (a.downloads || 0);
            if (sortBy === 'rating') return (b.avg_rating || 0) - (a.avg_rating || 0);
            // newest not strictly implemented in mock type, assume backend sort might be better but let's keep client sort
            return 0;
        });

        return result;
    }, [agents, selectedCategory, searchQuery, sortBy, priceFilter]);

    const featuredAgents = agents.filter(a => a.featured);

    return (
        <div className="min-h-screen bg-gray-950 p-8">
            {/* Header */}
            <div className="flex items-center justify-between mb-8">
                <div>
                    <h1 className="text-3xl font-bold text-white mb-2">Agent Marketplace</h1>
                    <p className="text-gray-400">Discover and install AI agents built by the community</p>
                </div>

                <Link
                    href="/dashboard/marketplace/submit"
                    className="px-6 py-3 bg-purple-600 hover:bg-purple-700 text-white font-semibold rounded-lg transition-colors"
                >
                    Submit Your Agent
                </Link>
            </div>

            {isLoading ? (
                <div className="text-center py-20 text-gray-500">Loading marketplace...</div>
            ) : (
                <>
                    {/* Featured Banner */}
                    {featuredAgents.length > 0 && (
                        <div className="mb-8">
                            <FeaturedBanner agent={featuredAgents[0]} />
                        </div>
                    )}

                    {/* Search and Filters */}
                    <div className="flex flex-wrap items-center gap-4 mb-6">
                        {/* Search */}
                        <div className="flex-1 min-w-[300px]">
                            <input
                                type="text"
                                placeholder="Search agents..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="w-full px-4 py-3 bg-gray-900/50 border border-white/10 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-purple-500"
                            />
                        </div>

                        {/* Sort */}
                        <select
                            value={sortBy}
                            onChange={(e) => setSortBy(e.target.value as any)}
                            className="px-4 py-3 bg-gray-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-purple-500"
                        >
                            <option value="downloads">Most Popular</option>
                            <option value="rating">Highest Rated</option>
                            <option value="newest">Newest</option>
                        </select>

                        {/* Price Filter */}
                        <select
                            value={priceFilter}
                            onChange={(e) => setPriceFilter(e.target.value as any)}
                            className="px-4 py-3 bg-gray-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-purple-500"
                        >
                            <option value="all">All Prices</option>
                            <option value="free">Free Only</option>
                            <option value="paid">Paid Only</option>
                        </select>
                    </div>

                    {/* Main Content */}
                    <div className="flex gap-8">
                        {/* Sidebar - Categories */}
                        <div className="w-64 flex-shrink-0">
                            <h3 className="text-white font-semibold mb-4">Categories</h3>
                            <div className="space-y-1">
                                {categories.map((cat) => (
                                    <button
                                        key={cat.id}
                                        onClick={() => setSelectedCategory(cat.id)}
                                        className={`w-full px-4 py-2 rounded-lg text-left flex items-center justify-between transition-colors ${selectedCategory === cat.id
                                            ? 'bg-purple-600 text-white'
                                            : 'text-gray-400 hover:bg-white/5 hover:text-white'
                                            }`}
                                    >
                                        <span>{cat.name}</span>
                                        <span className="text-sm opacity-60">{cat.count}</span>
                                    </button>
                                ))}
                            </div>

                            {/* Stats */}
                            <div className="mt-8 p-4 bg-gray-900/50 rounded-xl border border-white/10">
                                <h4 className="text-white font-medium mb-3">Marketplace Stats</h4>
                                <div className="space-y-2 text-sm">
                                    <div className="flex justify-between">
                                        <span className="text-gray-400">Total Agents</span>
                                        <span className="text-white">{agents.length}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-gray-400">Contributors</span>
                                        <span className="text-white">
                                            {new Set(agents.map(a => a.contributor_name)).size}
                                        </span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span className="text-gray-400">Total Installs</span>
                                        <span className="text-white">
                                            {formatDownloads(agents.reduce((acc, a) => acc + (a.downloads || 0), 0))}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Agent Grid */}
                        <div className="flex-1">
                            {/* Results count */}
                            <div className="mb-4 text-gray-400">
                                Showing {filteredAgents.length} agents
                            </div>

                            {/* Grid */}
                            <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
                                {filteredAgents.map((agent) => (
                                    <AgentCard key={agent.id} agent={agent} />
                                ))}
                            </div>

                            {/* Empty state */}
                            {filteredAgents.length === 0 && (
                                <div className="text-center py-16">
                                    <div className="text-6xl mb-4">🔍</div>
                                    <h3 className="text-xl font-semibold text-white mb-2">No agents found</h3>
                                    <p className="text-gray-400">Try adjusting your search or filters</p>
                                </div>
                            )}
                        </div>
                    </div>
                </>
            )}
        </div>
    );
}
