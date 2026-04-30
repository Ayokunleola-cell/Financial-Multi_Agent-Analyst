'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';

// Types
interface AgentTemplate {
    id: string;
    name: string;
    description: string;
    category: string;
    difficulty: string;
    tags: string[];
    icon: string;
    color: string;
    estimated_setup_time: number;
    required_integrations: string[];
    use_count: number;
    rating: number;
    is_official: boolean;
}

interface CustomAgent {
    id: string;
    name: string;
    description: string;
    template_id: string | null;
    current_version: string | null;
    published_version: string | null;
    is_active: boolean;
    is_published: boolean;
    tags: string[];
    icon: string;
    color: string;
    execution_count: number;
    success_rate: number;
    created_at: string;
    updated_at: string;
}

// Mock data
const mockTemplates: AgentTemplate[] = [
    {
        id: 'tpl-invoice-processing',
        name: 'Invoice Processing Agent',
        description: 'Automatically extract, validate, and process invoices with intelligent routing for approvals.',
        category: 'financial',
        difficulty: 'intermediate',
        tags: ['invoice', 'accounts-payable', 'automation'],
        icon: '📄',
        color: '#10b981',
        estimated_setup_time: 30,
        required_integrations: ['quickbooks'],
        use_count: 1250,
        rating: 4.8,
        is_official: true,
    },
    {
        id: 'tpl-expense-management',
        name: 'Expense Management Agent',
        description: 'Intelligent expense categorization, policy compliance checking, and automated approvals.',
        category: 'financial',
        difficulty: 'intermediate',
        tags: ['expense', 'reimbursement', 'policy'],
        icon: '💰',
        color: '#f59e0b',
        estimated_setup_time: 45,
        required_integrations: ['payroll'],
        use_count: 890,
        rating: 4.6,
        is_official: true,
    },
    {
        id: 'tpl-lead-scoring',
        name: 'Lead Scoring Agent',
        description: 'Automatically score and qualify leads using AI, with intelligent routing to sales teams.',
        category: 'sales',
        difficulty: 'intermediate',
        tags: ['leads', 'scoring', 'sales'],
        icon: '🎯',
        color: '#3b82f6',
        estimated_setup_time: 40,
        required_integrations: ['salesforce', 'clearbit'],
        use_count: 720,
        rating: 4.7,
        is_official: true,
    },
    {
        id: 'tpl-bank-reconciliation',
        name: 'Bank Reconciliation Agent',
        description: 'Automate daily bank reconciliation with AI-powered transaction matching.',
        category: 'financial',
        difficulty: 'advanced',
        tags: ['banking', 'reconciliation', 'automation'],
        icon: '🏦',
        color: '#8b5cf6',
        estimated_setup_time: 60,
        required_integrations: ['plaid', 'quickbooks'],
        use_count: 450,
        rating: 4.9,
        is_official: true,
    },
    {
        id: 'tpl-contract-renewal',
        name: 'Contract Renewal Agent',
        description: 'Proactively manage contract renewals with AI-powered churn prediction.',
        category: 'sales',
        difficulty: 'advanced',
        tags: ['contracts', 'renewal', 'churn'],
        icon: '📝',
        color: '#ec4899',
        estimated_setup_time: 50,
        required_integrations: ['salesforce'],
        use_count: 380,
        rating: 4.5,
        is_official: true,
    },
    {
        id: 'tpl-employee-onboarding',
        name: 'Employee Onboarding Agent',
        description: 'Streamline new hire onboarding with automated provisioning and scheduling.',
        category: 'hr',
        difficulty: 'intermediate',
        tags: ['hr', 'onboarding', 'employees'],
        icon: '👋',
        color: '#06b6d4',
        estimated_setup_time: 60,
        required_integrations: ['google_workspace', 'slack'],
        use_count: 560,
        rating: 4.7,
        is_official: true,
    },
];

const mockAgents: CustomAgent[] = [
    {
        id: 'agent-001',
        name: 'Q1 Invoice Processor',
        description: 'Custom invoice processing for Q1 reports',
        template_id: 'tpl-invoice-processing',
        current_version: 'ver-001',
        published_version: 'ver-001',
        is_active: true,
        is_published: true,
        tags: ['invoice', 'q1'],
        icon: '📄',
        color: '#10b981',
        execution_count: 234,
        success_rate: 98.5,
        created_at: '2024-01-15T10:30:00Z',
        updated_at: '2024-02-01T14:20:00Z',
    },
    {
        id: 'agent-002',
        name: 'Sales Lead Qualifier',
        description: 'Automated lead scoring and routing',
        template_id: 'tpl-lead-scoring',
        current_version: 'ver-003',
        published_version: 'ver-002',
        is_active: true,
        is_published: true,
        tags: ['sales', 'leads'],
        icon: '🎯',
        color: '#3b82f6',
        execution_count: 1567,
        success_rate: 96.2,
        created_at: '2024-01-10T09:00:00Z',
        updated_at: '2024-02-03T16:45:00Z',
    },
];

// Category colors
const categoryColors: Record<string, string> = {
    financial: '#10b981',
    sales: '#3b82f6',
    hr: '#8b5cf6',
    operations: '#f59e0b',
    customer_success: '#ec4899',
};

// Difficulty badges
const difficultyConfig: Record<string, { color: string; label: string }> = {
    beginner: { color: '#22c55e', label: 'Beginner' },
    intermediate: { color: '#f59e0b', label: 'Intermediate' },
    advanced: { color: '#f43f5e', label: 'Advanced' },
    expert: { color: '#8b5cf6', label: 'Expert' },
};

// Template Card Component
function TemplateCard({ template }: { template: AgentTemplate }) {
    const diffConfig = difficultyConfig[template.difficulty] || difficultyConfig.intermediate;

    return (
        <div className="bg-gray-900/50 rounded-2xl border border-white/10 overflow-hidden hover:border-purple-500/50 transition-all duration-300 group">
            {/* Header */}
            <div
                className="p-6 relative overflow-hidden"
                style={{ background: `linear-gradient(135deg, ${template.color}20, transparent)` }}
            >
                {/* Icon */}
                <div
                    className="w-14 h-14 rounded-xl flex items-center justify-center text-3xl mb-4"
                    style={{ backgroundColor: `${template.color}30` }}
                >
                    {template.icon}
                </div>

                {/* Official badge */}
                {template.is_official && (
                    <div className="absolute top-4 right-4 bg-purple-500/20 text-purple-400 px-2 py-1 rounded-full text-xs font-medium flex items-center gap-1">
                        <span>✓</span> Official
                    </div>
                )}

                <h3 className="text-lg font-semibold text-white mb-2">{template.name}</h3>
                <p className="text-gray-400 text-sm line-clamp-2">{template.description}</p>
            </div>

            {/* Meta */}
            <div className="px-6 py-4 border-t border-white/5">
                <div className="flex items-center justify-between mb-3">
                    <span
                        className="px-2 py-1 rounded-md text-xs font-medium capitalize"
                        style={{ backgroundColor: `${categoryColors[template.category]}20`, color: categoryColors[template.category] }}
                    >
                        {template.category}
                    </span>
                    <span
                        className="px-2 py-1 rounded-md text-xs font-medium"
                        style={{ backgroundColor: `${diffConfig.color}20`, color: diffConfig.color }}
                    >
                        {diffConfig.label}
                    </span>
                </div>

                {/* Tags */}
                <div className="flex flex-wrap gap-1 mb-4">
                    {template.tags.slice(0, 3).map((tag) => (
                        <span key={tag} className="bg-white/5 text-gray-400 px-2 py-0.5 rounded text-xs">
                            {tag}
                        </span>
                    ))}
                </div>

                {/* Stats */}
                <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-1 text-gray-400">
                        <span>⏱️</span>
                        <span>{template.estimated_setup_time}min</span>
                    </div>
                    <div className="flex items-center gap-1 text-gray-400">
                        <span>⭐</span>
                        <span>{template.rating}</span>
                    </div>
                    <div className="flex items-center gap-1 text-gray-400">
                        <span>📊</span>
                        <span>{template.use_count.toLocaleString()}</span>
                    </div>
                </div>
            </div>

            {/* Action */}
            <div className="px-6 pb-6">
                <Link
                    href={`/dashboard/agents/builder/new?template=${template.id}`}
                    className="w-full flex items-center justify-center gap-2 bg-purple-600 hover:bg-purple-700 text-white py-2.5 rounded-lg font-medium transition-colors"
                >
                    <span>🚀</span>
                    <span>Use Template</span>
                </Link>
            </div>
        </div>
    );
}

// Agent Card Component
function AgentCard({ agent }: { agent: CustomAgent }) {
    return (
        <div className="bg-gray-900/50 rounded-2xl border border-white/10 overflow-hidden hover:border-purple-500/50 transition-all duration-300">
            <div className="p-6">
                <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                        <div
                            className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl"
                            style={{ backgroundColor: `${agent.color}30` }}
                        >
                            {agent.icon}
                        </div>
                        <div>
                            <h3 className="text-lg font-semibold text-white">{agent.name}</h3>
                            <p className="text-gray-400 text-sm">
                                {agent.is_published ? (
                                    <span className="text-green-400">● Published</span>
                                ) : (
                                    <span className="text-yellow-400">● Draft</span>
                                )}
                            </p>
                        </div>
                    </div>

                    {/* Actions dropdown */}
                    <button className="text-gray-400 hover:text-white p-2 rounded-lg hover:bg-white/10 transition-colors">
                        <span>⋮</span>
                    </button>
                </div>

                <p className="text-gray-400 text-sm mb-4 line-clamp-2">{agent.description}</p>

                {/* Stats */}
                <div className="grid grid-cols-3 gap-4 mb-4">
                    <div className="bg-white/5 rounded-lg p-3 text-center">
                        <div className="text-xl font-bold text-white">{agent.execution_count}</div>
                        <div className="text-xs text-gray-400">Executions</div>
                    </div>
                    <div className="bg-white/5 rounded-lg p-3 text-center">
                        <div className="text-xl font-bold text-green-400">{agent.success_rate}%</div>
                        <div className="text-xs text-gray-400">Success</div>
                    </div>
                    <div className="bg-white/5 rounded-lg p-3 text-center">
                        <div className="text-sm font-medium text-white">
                            {new Date(agent.updated_at).toLocaleDateString()}
                        </div>
                        <div className="text-xs text-gray-400">Updated</div>
                    </div>
                </div>

                {/* Tags */}
                <div className="flex flex-wrap gap-1 mb-4">
                    {agent.tags.map((tag) => (
                        <span key={tag} className="bg-white/5 text-gray-400 px-2 py-0.5 rounded text-xs">
                            {tag}
                        </span>
                    ))}
                </div>

                {/* Actions */}
                <div className="flex gap-2">
                    <Link
                        href={`/dashboard/agents/builder/${agent.id}`}
                        className="flex-1 flex items-center justify-center gap-2 bg-purple-600 hover:bg-purple-700 text-white py-2 rounded-lg font-medium transition-colors text-sm"
                    >
                        <span>✏️</span>
                        <span>Edit</span>
                    </Link>
                    <button className="flex items-center justify-center gap-2 bg-green-600/20 hover:bg-green-600/30 text-green-400 px-4 py-2 rounded-lg font-medium transition-colors text-sm">
                        <span>▶️</span>
                        <span>Run</span>
                    </button>
                </div>
            </div>
        </div>
    );
}

// Main Page Component
export default function AgentBuilderPage() {
    const [activeTab, setActiveTab] = useState<'my-agents' | 'templates'>('my-agents');
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedCategory, setSelectedCategory] = useState<string>('all');

    const categories = [
        { id: 'all', name: 'All', count: mockTemplates.length },
        { id: 'financial', name: 'Financial', count: 3 },
        { id: 'sales', name: 'Sales', count: 2 },
        { id: 'hr', name: 'HR', count: 1 },
        { id: 'operations', name: 'Operations', count: 0 },
        { id: 'customer_success', name: 'Customer Success', count: 0 },
    ];

    // Filter templates
    const filteredTemplates = mockTemplates.filter((t) => {
        const matchesSearch =
            !searchQuery ||
            t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
            t.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
            t.tags.some((tag) => tag.toLowerCase().includes(searchQuery.toLowerCase()));

        const matchesCategory = selectedCategory === 'all' || t.category === selectedCategory;

        return matchesSearch && matchesCategory;
    });

    // Filter agents
    const filteredAgents = mockAgents.filter((a) => {
        return (
            !searchQuery ||
            a.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
            a.description.toLowerCase().includes(searchQuery.toLowerCase())
        );
    });

    return (
        <div className="min-h-screen bg-gray-950 p-8">
            {/* Header */}
            <div className="mb-8">
                <div className="flex items-center justify-between mb-6">
                    <div>
                        <h1 className="text-3xl font-bold text-white mb-2">Agent Builder Studio</h1>
                        <p className="text-gray-400">Create, customize, and manage your AI agents</p>
                    </div>

                    <Link
                        href="/dashboard/agents/builder/new"
                        className="flex items-center gap-2 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white px-6 py-3 rounded-xl font-medium transition-all shadow-lg shadow-purple-500/25"
                    >
                        <span className="text-xl">+</span>
                        <span>Create Agent</span>
                    </Link>
                </div>

                {/* Tabs */}
                <div className="flex items-center gap-4 border-b border-white/10">
                    <button
                        onClick={() => setActiveTab('my-agents')}
                        className={`px-4 py-3 font-medium transition-colors relative ${activeTab === 'my-agents'
                                ? 'text-white'
                                : 'text-gray-400 hover:text-gray-300'
                            }`}
                    >
                        My Agents
                        <span className="ml-2 bg-purple-500/20 text-purple-400 px-2 py-0.5 rounded-full text-xs">
                            {mockAgents.length}
                        </span>
                        {activeTab === 'my-agents' && (
                            <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-purple-500" />
                        )}
                    </button>
                    <button
                        onClick={() => setActiveTab('templates')}
                        className={`px-4 py-3 font-medium transition-colors relative ${activeTab === 'templates'
                                ? 'text-white'
                                : 'text-gray-400 hover:text-gray-300'
                            }`}
                    >
                        Template Library
                        <span className="ml-2 bg-white/10 text-gray-400 px-2 py-0.5 rounded-full text-xs">
                            {mockTemplates.length}
                        </span>
                        {activeTab === 'templates' && (
                            <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-purple-500" />
                        )}
                    </button>
                </div>
            </div>

            {/* Search and Filters */}
            <div className="flex items-center gap-4 mb-6">
                <div className="flex-1 relative">
                    <span className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400">🔍</span>
                    <input
                        type="text"
                        placeholder={activeTab === 'my-agents' ? 'Search your agents...' : 'Search templates...'}
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="w-full bg-gray-900/50 border border-white/10 rounded-xl pl-12 pr-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent"
                    />
                </div>

                {activeTab === 'templates' && (
                    <div className="flex gap-2">
                        {categories.map((cat) => (
                            <button
                                key={cat.id}
                                onClick={() => setSelectedCategory(cat.id)}
                                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${selectedCategory === cat.id
                                        ? 'bg-purple-600 text-white'
                                        : 'bg-gray-900/50 text-gray-400 hover:bg-gray-800 hover:text-white'
                                    }`}
                            >
                                {cat.name}
                                {cat.count > 0 && (
                                    <span className="ml-1 opacity-60">({cat.count})</span>
                                )}
                            </button>
                        ))}
                    </div>
                )}
            </div>

            {/* Content */}
            {activeTab === 'my-agents' ? (
                <div>
                    {filteredAgents.length === 0 ? (
                        <div className="text-center py-16">
                            <div className="text-6xl mb-4">🤖</div>
                            <h3 className="text-xl font-semibold text-white mb-2">No agents yet</h3>
                            <p className="text-gray-400 mb-6">Create your first agent from a template or start from scratch</p>
                            <Link
                                href="/dashboard/agents/builder/new"
                                className="inline-flex items-center gap-2 bg-purple-600 hover:bg-purple-700 text-white px-6 py-3 rounded-xl font-medium transition-colors"
                            >
                                <span>+</span>
                                <span>Create Your First Agent</span>
                            </Link>
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {filteredAgents.map((agent) => (
                                <AgentCard key={agent.id} agent={agent} />
                            ))}
                        </div>
                    )}
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {filteredTemplates.map((template) => (
                        <TemplateCard key={template.id} template={template} />
                    ))}
                </div>
            )}

            {/* Quick Actions */}
            <div className="fixed bottom-8 right-8 flex flex-col gap-2">
                <button className="w-14 h-14 bg-purple-600 hover:bg-purple-700 text-white rounded-full shadow-lg shadow-purple-500/25 flex items-center justify-center text-2xl transition-all hover:scale-110">
                    +
                </button>
            </div>
        </div>
    );
}
