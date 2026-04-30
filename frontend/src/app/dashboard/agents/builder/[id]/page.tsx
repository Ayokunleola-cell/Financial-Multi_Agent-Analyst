'use client';

import React, { useState, useCallback } from 'react';
import Link from 'next/link';
import dynamic from 'next/dynamic';
import { useParams, useRouter, useSearchParams } from 'next/navigation';

// Dynamically import ReactFlow component (client-side only)
const WorkflowDesigner = dynamic(
    () => import('@/components/agents/builder/WorkflowDesigner'),
    { ssr: false, loading: () => <WorkflowDesignerSkeleton /> }
);

// Loading skeleton
function WorkflowDesignerSkeleton() {
    return (
        <div className="flex h-full bg-gray-950 animate-pulse">
            <div className="w-64 bg-gray-900/50 p-4">
                <div className="h-8 bg-gray-800 rounded mb-4" />
                <div className="space-y-2">
                    {[1, 2, 3, 4, 5].map((i) => (
                        <div key={i} className="h-12 bg-gray-800 rounded" />
                    ))}
                </div>
            </div>
            <div className="flex-1 flex items-center justify-center">
                <div className="text-gray-500">Loading workflow designer...</div>
            </div>
            <div className="w-80 bg-gray-900/50 p-4">
                <div className="h-8 bg-gray-800 rounded mb-4" />
                <div className="space-y-4">
                    <div className="h-24 bg-gray-800 rounded" />
                    <div className="h-24 bg-gray-800 rounded" />
                </div>
            </div>
        </div>
    );
}

// Version history sidebar
function VersionHistory({
    versions,
    currentVersion,
    onSelectVersion,
}: {
    versions: any[];
    currentVersion: string | null;
    onSelectVersion: (id: string) => void;
}) {
    return (
        <div className="bg-gray-900/95 rounded-xl border border-white/10 p-4 w-72 max-h-[500px] overflow-y-auto">
            <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
                <span>📜</span> Version History
            </h3>

            <div className="space-y-2">
                {versions.map((version) => (
                    <button
                        key={version.id}
                        onClick={() => onSelectVersion(version.id)}
                        className={`w-full p-3 rounded-lg text-left transition-all ${currentVersion === version.id
                                ? 'bg-purple-500/20 border border-purple-500/50'
                                : 'bg-white/5 hover:bg-white/10 border border-transparent'
                            }`}
                    >
                        <div className="flex items-center justify-between mb-1">
                            <span className="font-medium text-white text-sm">
                                v{version.version_number}
                            </span>
                            <span
                                className={`px-2 py-0.5 rounded text-xs ${version.status === 'published'
                                        ? 'bg-green-500/20 text-green-400'
                                        : version.status === 'draft'
                                            ? 'bg-yellow-500/20 text-yellow-400'
                                            : 'bg-gray-500/20 text-gray-400'
                                    }`}
                            >
                                {version.status}
                            </span>
                        </div>
                        <p className="text-xs text-gray-400 line-clamp-1">{version.message || 'No message'}</p>
                        <p className="text-xs text-gray-500 mt-1">
                            {new Date(version.created_at).toLocaleDateString()}
                        </p>
                    </button>
                ))}
            </div>
        </div>
    );
}

// Save dialog
function SaveDialog({
    isOpen,
    onClose,
    onSave,
}: {
    isOpen: boolean;
    onClose: () => void;
    onSave: (message: string, level: string) => void;
}) {
    const [message, setMessage] = useState('');
    const [level, setLevel] = useState('patch');

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
            <div className="bg-gray-900 rounded-2xl border border-white/10 p-6 w-full max-w-md">
                <h2 className="text-xl font-bold text-white mb-4">Save Version</h2>

                <div className="mb-4">
                    <label className="block text-sm text-gray-400 mb-2">Version Message</label>
                    <textarea
                        value={message}
                        onChange={(e) => setMessage(e.target.value)}
                        placeholder="Describe your changes..."
                        rows={3}
                        className="w-full bg-gray-800 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-purple-500 resize-none"
                    />
                </div>

                <div className="mb-6">
                    <label className="block text-sm text-gray-400 mb-2">Version Increment</label>
                    <div className="flex gap-2">
                        {['patch', 'minor', 'major'].map((l) => (
                            <button
                                key={l}
                                onClick={() => setLevel(l)}
                                className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors ${level === l
                                        ? 'bg-purple-600 text-white'
                                        : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                                    }`}
                            >
                                {l.charAt(0).toUpperCase() + l.slice(1)}
                            </button>
                        ))}
                    </div>
                    <p className="text-xs text-gray-500 mt-2">
                        {level === 'patch' && 'Small changes, bug fixes (1.0.0 → 1.0.1)'}
                        {level === 'minor' && 'New features, backwards compatible (1.0.0 → 1.1.0)'}
                        {level === 'major' && 'Breaking changes (1.0.0 → 2.0.0)'}
                    </p>
                </div>

                <div className="flex gap-3">
                    <button
                        onClick={onClose}
                        className="flex-1 py-2 px-4 bg-gray-800 hover:bg-gray-700 text-white rounded-lg font-medium transition-colors"
                    >
                        Cancel
                    </button>
                    <button
                        onClick={() => {
                            onSave(message, level);
                            onClose();
                        }}
                        className="flex-1 py-2 px-4 bg-purple-600 hover:bg-purple-700 text-white rounded-lg font-medium transition-colors"
                    >
                        Save Version
                    </button>
                </div>
            </div>
        </div>
    );
}

// Main Editor Page
export default function AgentEditorPage() {
    const params = useParams();
    const router = useRouter();
    const searchParams = useSearchParams();

    const agentId = params?.id as string;
    const templateId = searchParams?.get('template');
    const isNew = agentId === 'new';

    // State
    const [agentName, setAgentName] = useState(isNew ? 'New Agent' : 'My Custom Agent');
    const [isSaveDialogOpen, setIsSaveDialogOpen] = useState(false);
    const [showVersionHistory, setShowVersionHistory] = useState(false);
    const [nodes, setNodes] = useState<any[]>([]);
    const [edges, setEdges] = useState<any[]>([]);

    // Mock versions
    const [versions] = useState([
        { id: 'ver-003', version_number: '1.2.0', status: 'draft', message: 'Added new condition node', created_at: '2024-02-03T10:00:00Z' },
        { id: 'ver-002', version_number: '1.1.0', status: 'published', message: 'Improved AI processing', created_at: '2024-02-01T14:00:00Z' },
        { id: 'ver-001', version_number: '1.0.0', status: 'archived', message: 'Initial version', created_at: '2024-01-15T09:00:00Z' },
    ]);
    const [currentVersion, setCurrentVersion] = useState('ver-003');

    // Initial nodes for new agent from template
    const initialNodes = templateId ? [
        {
            id: 'trigger-1',
            type: 'custom',
            position: { x: 100, y: 200 },
            data: {
                label: 'Document Upload',
                nodeType: 'trigger',
                description: 'Triggered when document is uploaded',
                config: { trigger_type: 'file_upload' },
            },
        },
        {
            id: 'ai-1',
            type: 'custom',
            position: { x: 350, y: 200 },
            data: {
                label: 'Extract Data',
                nodeType: 'ai',
                description: 'AI-powered data extraction',
                config: { model: 'document-ai' },
            },
        },
        {
            id: 'condition-1',
            type: 'custom',
            position: { x: 600, y: 200 },
            data: {
                label: 'Validate',
                nodeType: 'condition',
                description: 'Check validation rules',
                config: { condition: 'confidence > 0.9' },
            },
        },
        {
            id: 'action-1',
            type: 'custom',
            position: { x: 850, y: 150 },
            data: {
                label: 'Process',
                nodeType: 'action',
                description: 'Process approved items',
                config: {},
            },
        },
        {
            id: 'review-1',
            type: 'custom',
            position: { x: 850, y: 300 },
            data: {
                label: 'Human Review',
                nodeType: 'human_review',
                description: 'Manual review required',
                config: { assignee_role: 'manager' },
            },
        },
    ] : [];

    const initialEdges = templateId ? [
        { id: 'e1', source: 'trigger-1', target: 'ai-1', type: 'smoothstep', animated: true, style: { stroke: '#6366f1', strokeWidth: 2 } },
        { id: 'e2', source: 'ai-1', target: 'condition-1', type: 'smoothstep', animated: true, style: { stroke: '#6366f1', strokeWidth: 2 } },
        { id: 'e3', source: 'condition-1', target: 'action-1', type: 'smoothstep', animated: true, style: { stroke: '#22c55e', strokeWidth: 2 }, label: 'Pass' },
        { id: 'e4', source: 'condition-1', target: 'review-1', type: 'smoothstep', animated: true, style: { stroke: '#f43f5e', strokeWidth: 2 }, label: 'Fail' },
    ] : [];

    // Handlers
    const handleSave = useCallback((nodes: any[], edges: any[]) => {
        setNodes(nodes);
        setEdges(edges);
        setIsSaveDialogOpen(true);
    }, []);

    const handleSaveVersion = useCallback((message: string, level: string) => {
        console.log('Saving version:', { message, level, nodes, edges });
        // TODO: Call API to save version
    }, [nodes, edges]);

    const handlePublish = useCallback(() => {
        console.log('Publishing current version');
        // TODO: Call API to publish version
    }, []);

    const handleSelectVersion = useCallback((versionId: string) => {
        setCurrentVersion(versionId);
        console.log('Loading version:', versionId);
        // TODO: Load version from API
    }, []);

    return (
        <div className="h-screen flex flex-col bg-gray-950">
            {/* Header */}
            <header className="border-b border-white/10 bg-gray-900/50 px-6 py-3 flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <Link
                        href="/dashboard/agents/builder"
                        className="text-gray-400 hover:text-white transition-colors"
                    >
                        ← Back
                    </Link>

                    <div className="h-6 w-px bg-white/10" />

                    <div className="flex items-center gap-2">
                        <span className="text-2xl">🤖</span>
                        <input
                            type="text"
                            value={agentName}
                            onChange={(e) => setAgentName(e.target.value)}
                            className="bg-transparent text-white text-lg font-semibold focus:outline-none focus:ring-2 focus:ring-purple-500 rounded px-2 py-1"
                        />
                    </div>

                    {currentVersion && (
                        <span className="bg-purple-500/20 text-purple-400 px-2 py-1 rounded text-sm">
                            v{versions.find(v => v.id === currentVersion)?.version_number}
                        </span>
                    )}
                </div>

                <div className="flex items-center gap-2">
                    <button
                        onClick={() => setShowVersionHistory(!showVersionHistory)}
                        className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${showVersionHistory
                                ? 'bg-purple-600 text-white'
                                : 'bg-gray-800 text-gray-400 hover:bg-gray-700 hover:text-white'
                            }`}
                    >
                        📜 History
                    </button>

                    <button
                        onClick={() => setIsSaveDialogOpen(true)}
                        className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-sm font-medium transition-colors"
                    >
                        💾 Save
                    </button>

                    <button
                        onClick={handlePublish}
                        className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium transition-colors"
                    >
                        🚀 Publish
                    </button>

                    <button
                        className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-sm font-medium transition-colors"
                    >
                        ▶️ Test Run
                    </button>
                </div>
            </header>

            {/* Main Content */}
            <div className="flex-1 flex overflow-hidden">
                {/* Workflow Designer */}
                <div className="flex-1 relative">
                    <WorkflowDesigner
                        agentId={agentId}
                        initialNodes={initialNodes}
                        initialEdges={initialEdges}
                        onSave={handleSave}
                    />
                </div>

                {/* Version History Panel */}
                {showVersionHistory && (
                    <div className="border-l border-white/10 p-4">
                        <VersionHistory
                            versions={versions}
                            currentVersion={currentVersion}
                            onSelectVersion={handleSelectVersion}
                        />
                    </div>
                )}
            </div>

            {/* Save Dialog */}
            <SaveDialog
                isOpen={isSaveDialogOpen}
                onClose={() => setIsSaveDialogOpen(false)}
                onSave={handleSaveVersion}
            />
        </div>
    );
}
