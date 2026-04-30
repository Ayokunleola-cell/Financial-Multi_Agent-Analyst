'use client';

import React, { useCallback, useState, useRef, useMemo } from 'react';
import ReactFlow, {
    Node,
    Edge,
    Controls,
    Background,
    MiniMap,
    useNodesState,
    useEdgesState,
    addEdge,
    Connection,
    MarkerType,
    Panel,
    NodeTypes,
    EdgeTypes,
    BackgroundVariant,
} from 'reactflow';
import 'reactflow/dist/style.css';

// Node type colors
const nodeColors: Record<string, string> = {
    trigger: '#22c55e',
    action: '#3b82f6',
    condition: '#f59e0b',
    loop: '#8b5cf6',
    ai: '#ec4899',
    integration: '#06b6d4',
    human_review: '#14b8a6',
    transform: '#6366f1',
    notification: '#f43f5e',
    delay: '#64748b',
};

// Node icons (using emojis for simplicity, can be replaced with SVG icons)
const nodeIcons: Record<string, string> = {
    trigger: '▶️',
    action: '⚡',
    condition: '🔀',
    loop: '🔁',
    ai: '🧠',
    integration: '🔌',
    human_review: '👤',
    transform: '🔄',
    notification: '🔔',
    delay: '⏱️',
};

// Custom Node Component
function CustomNode({ data, selected }: { data: any; selected: boolean }) {
    const color = nodeColors[data.nodeType] || '#6366f1';

    return (
        <div
            className={`
        relative rounded-xl shadow-lg border-2 min-w-[180px]
        transition-all duration-200
        ${selected ? 'ring-2 ring-offset-2' : ''}
      `}
            style={{
                borderColor: selected ? color : 'rgba(255,255,255,0.1)',
                background: 'linear-gradient(135deg, rgba(30,30,40,0.95), rgba(20,20,30,0.98))',
                boxShadow: selected ? `0 0 20px ${color}40` : '0 4px 20px rgba(0,0,0,0.3)',
            }}
        >
            {/* Header */}
            <div
                className="px-4 py-2 rounded-t-xl flex items-center gap-2"
                style={{ backgroundColor: `${color}20` }}
            >
                <span className="text-xl">{nodeIcons[data.nodeType] || '📦'}</span>
                <span className="font-semibold text-white text-sm">{data.label}</span>
            </div>

            {/* Body */}
            <div className="px-4 py-3">
                <p className="text-xs text-gray-400">{data.description || 'No description'}</p>

                {/* Status indicator */}
                {data.status && (
                    <div className="mt-2 flex items-center gap-1">
                        <div
                            className="w-2 h-2 rounded-full animate-pulse"
                            style={{
                                backgroundColor:
                                    data.status === 'running' ? '#22c55e' :
                                        data.status === 'error' ? '#f43f5e' :
                                            data.status === 'waiting' ? '#f59e0b' :
                                                '#64748b',
                            }}
                        />
                        <span className="text-xs text-gray-500 capitalize">{data.status}</span>
                    </div>
                )}
            </div>

            {/* Input Handle */}
            {data.nodeType !== 'trigger' && (
                <div
                    className="absolute -left-2 top-1/2 transform -translate-y-1/2 w-4 h-4 rounded-full border-2 border-white bg-gray-800"
                    style={{ borderColor: color }}
                />
            )}

            {/* Output Handle */}
            {data.nodeType !== 'notification' && (
                <div
                    className="absolute -right-2 top-1/2 transform -translate-y-1/2 w-4 h-4 rounded-full border-2 border-white bg-gray-800"
                    style={{ borderColor: color }}
                />
            )}

            {/* Condition outputs */}
            {(data.nodeType === 'condition' || data.nodeType === 'human_review') && (
                <>
                    <div
                        className="absolute -right-2 top-1/3 transform -translate-y-1/2 w-4 h-4 rounded-full border-2 bg-gray-800"
                        style={{ borderColor: '#22c55e' }}
                    />
                    <div
                        className="absolute -right-2 top-2/3 transform -translate-y-1/2 w-4 h-4 rounded-full border-2 bg-gray-800"
                        style={{ borderColor: '#f43f5e' }}
                    />
                </>
            )}
        </div>
    );
}

// Node palette item
function NodePaletteItem({
    type,
    name,
    icon,
    color,
    onDragStart,
}: {
    type: string;
    name: string;
    icon: string;
    color: string;
    onDragStart: (event: React.DragEvent, nodeType: string) => void;
}) {
    return (
        <div
            className="flex items-center gap-3 p-3 rounded-lg cursor-grab hover:bg-white/5 
                 border border-transparent hover:border-white/10 transition-all"
            draggable
            onDragStart={(e) => onDragStart(e, type)}
        >
            <div
                className="w-10 h-10 rounded-lg flex items-center justify-center text-xl"
                style={{ backgroundColor: `${color}20` }}
            >
                {icon}
            </div>
            <span className="text-sm text-gray-300">{name}</span>
        </div>
    );
}

// Node palette sidebar
function NodePalette({
    onDragStart,
}: {
    onDragStart: (event: React.DragEvent, nodeType: string) => void;
}) {
    const nodeTypes = [
        { type: 'trigger', name: 'Trigger', icon: '▶️', color: '#22c55e' },
        { type: 'action', name: 'Action', icon: '⚡', color: '#3b82f6' },
        { type: 'condition', name: 'Condition', icon: '🔀', color: '#f59e0b' },
        { type: 'ai', name: 'AI Node', icon: '🧠', color: '#ec4899' },
        { type: 'integration', name: 'Integration', icon: '🔌', color: '#06b6d4' },
        { type: 'human_review', name: 'Human Review', icon: '👤', color: '#14b8a6' },
        { type: 'transform', name: 'Transform', icon: '🔄', color: '#6366f1' },
        { type: 'notification', name: 'Notification', icon: '🔔', color: '#f43f5e' },
        { type: 'delay', name: 'Delay', icon: '⏱️', color: '#64748b' },
        { type: 'loop', name: 'Loop', icon: '🔁', color: '#8b5cf6' },
    ];

    return (
        <div className="bg-gray-900/95 rounded-xl border border-white/10 p-4 w-64">
            <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
                <span>📦</span> Node Types
            </h3>
            <div className="space-y-1">
                {nodeTypes.map((node) => (
                    <NodePaletteItem
                        key={node.type}
                        {...node}
                        onDragStart={onDragStart}
                    />
                ))}
            </div>
        </div>
    );
}

// Property panel for selected node
function PropertyPanel({
    selectedNode,
    onUpdate,
    onDelete,
}: {
    selectedNode: Node | null;
    onUpdate: (id: string, data: any) => void;
    onDelete: (id: string) => void;
}) {
    if (!selectedNode) {
        return (
            <div className="bg-gray-900/95 rounded-xl border border-white/10 p-4 w-80">
                <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
                    <span>⚙️</span> Properties
                </h3>
                <p className="text-gray-500 text-sm">Select a node to view properties</p>
            </div>
        );
    }

    const color = nodeColors[selectedNode.data.nodeType] || '#6366f1';

    return (
        <div className="bg-gray-900/95 rounded-xl border border-white/10 p-4 w-80">
            <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
                <span>⚙️</span> Properties
            </h3>

            {/* Node type badge */}
            <div className="mb-4">
                <span
                    className="px-3 py-1 rounded-full text-xs font-medium"
                    style={{ backgroundColor: `${color}20`, color }}
                >
                    {selectedNode.data.nodeType.replace('_', ' ').toUpperCase()}
                </span>
            </div>

            {/* Name input */}
            <div className="mb-4">
                <label className="block text-sm text-gray-400 mb-1">Name</label>
                <input
                    type="text"
                    value={selectedNode.data.label}
                    onChange={(e) =>
                        onUpdate(selectedNode.id, { ...selectedNode.data, label: e.target.value })
                    }
                    className="w-full bg-gray-800 border border-white/10 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
            </div>

            {/* Description input */}
            <div className="mb-4">
                <label className="block text-sm text-gray-400 mb-1">Description</label>
                <textarea
                    value={selectedNode.data.description || ''}
                    onChange={(e) =>
                        onUpdate(selectedNode.id, { ...selectedNode.data, description: e.target.value })
                    }
                    rows={3}
                    className="w-full bg-gray-800 border border-white/10 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500 resize-none"
                />
            </div>

            {/* Configuration based on node type */}
            {selectedNode.data.nodeType === 'trigger' && (
                <div className="mb-4">
                    <label className="block text-sm text-gray-400 mb-1">Trigger Type</label>
                    <select
                        value={selectedNode.data.config?.trigger_type || 'manual'}
                        onChange={(e) =>
                            onUpdate(selectedNode.id, {
                                ...selectedNode.data,
                                config: { ...selectedNode.data.config, trigger_type: e.target.value },
                            })
                        }
                        className="w-full bg-gray-800 border border-white/10 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
                    >
                        <option value="manual">Manual</option>
                        <option value="schedule">Schedule</option>
                        <option value="webhook">Webhook</option>
                        <option value="email">Email</option>
                        <option value="file_upload">File Upload</option>
                        <option value="api_call">API Call</option>
                    </select>
                </div>
            )}

            {selectedNode.data.nodeType === 'condition' && (
                <div className="mb-4">
                    <label className="block text-sm text-gray-400 mb-1">Condition Expression</label>
                    <input
                        type="text"
                        value={selectedNode.data.config?.condition || ''}
                        onChange={(e) =>
                            onUpdate(selectedNode.id, {
                                ...selectedNode.data,
                                config: { ...selectedNode.data.config, condition: e.target.value },
                            })
                        }
                        placeholder="e.g., amount > 1000"
                        className="w-full bg-gray-800 border border-white/10 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                </div>
            )}

            {selectedNode.data.nodeType === 'ai' && (
                <div className="mb-4">
                    <label className="block text-sm text-gray-400 mb-1">AI Model</label>
                    <select
                        value={selectedNode.data.config?.model || 'gpt-4'}
                        onChange={(e) =>
                            onUpdate(selectedNode.id, {
                                ...selectedNode.data,
                                config: { ...selectedNode.data.config, model: e.target.value },
                            })
                        }
                        className="w-full bg-gray-800 border border-white/10 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
                    >
                        <option value="gpt-4">GPT-4</option>
                        <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                        <option value="document-ai">Document AI</option>
                        <option value="custom">Custom Model</option>
                    </select>
                </div>
            )}

            {/* Delete button */}
            <button
                onClick={() => onDelete(selectedNode.id)}
                className="w-full mt-4 bg-red-500/20 hover:bg-red-500/30 text-red-400 rounded-lg py-2 text-sm font-medium transition-colors"
            >
                Delete Node
            </button>
        </div>
    );
}

// Main Workflow Designer Component
interface WorkflowDesignerProps {
    agentId?: string;
    initialNodes?: Node[];
    initialEdges?: Edge[];
    readonly?: boolean;
    onSave?: (nodes: Node[], edges: Edge[]) => void;
}

export default function WorkflowDesigner({
    agentId,
    initialNodes = [],
    initialEdges = [],
    readonly = false,
    onSave,
}: WorkflowDesignerProps) {
    const reactFlowWrapper = useRef<HTMLDivElement>(null);
    const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
    const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
    const [selectedNode, setSelectedNode] = useState<Node | null>(null);
    const [reactFlowInstance, setReactFlowInstance] = useState<any>(null);

    // Custom node types
    const nodeTypes: NodeTypes = useMemo(
        () => ({
            custom: CustomNode,
        }),
        []
    );

    // Handle connections
    const onConnect = useCallback(
        (params: Connection) => {
            setEdges((eds) =>
                addEdge(
                    {
                        ...params,
                        type: 'smoothstep',
                        animated: true,
                        style: { stroke: '#6366f1', strokeWidth: 2 },
                        markerEnd: {
                            type: MarkerType.ArrowClosed,
                            color: '#6366f1',
                        },
                    },
                    eds
                )
            );
        },
        [setEdges]
    );

    // Handle node selection
    const onNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
        setSelectedNode(node);
    }, []);

    // Handle pane click (deselect)
    const onPaneClick = useCallback(() => {
        setSelectedNode(null);
    }, []);

    // Handle drag start
    const onDragStart = useCallback((event: React.DragEvent, nodeType: string) => {
        event.dataTransfer.setData('application/reactflow', nodeType);
        event.dataTransfer.effectAllowed = 'move';
    }, []);

    // Handle drop
    const onDragOver = useCallback((event: React.DragEvent) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = 'move';
    }, []);

    const onDrop = useCallback(
        (event: React.DragEvent) => {
            event.preventDefault();

            const type = event.dataTransfer.getData('application/reactflow');

            if (typeof type === 'undefined' || !type || !reactFlowInstance) {
                return;
            }

            const position = reactFlowInstance.screenToFlowPosition({
                x: event.clientX,
                y: event.clientY,
            });

            const newNode: Node = {
                id: `${type}-${Date.now()}`,
                type: 'custom',
                position,
                data: {
                    label: type.charAt(0).toUpperCase() + type.slice(1).replace('_', ' '),
                    nodeType: type,
                    description: '',
                    config: {},
                },
            };

            setNodes((nds) => nds.concat(newNode));
        },
        [reactFlowInstance, setNodes]
    );

    // Update node data
    const updateNodeData = useCallback(
        (id: string, data: any) => {
            setNodes((nds) =>
                nds.map((node) => {
                    if (node.id === id) {
                        return { ...node, data };
                    }
                    return node;
                })
            );

            // Update selected node
            setSelectedNode((prev) => (prev?.id === id ? { ...prev, data } : prev));
        },
        [setNodes]
    );

    // Delete node
    const deleteNode = useCallback(
        (id: string) => {
            setNodes((nds) => nds.filter((node) => node.id !== id));
            setEdges((eds) => eds.filter((edge) => edge.source !== id && edge.target !== id));
            setSelectedNode(null);
        },
        [setNodes, setEdges]
    );

    // Save workflow
    const handleSave = useCallback(() => {
        if (onSave) {
            onSave(nodes, edges);
        }
    }, [nodes, edges, onSave]);

    return (
        <div className="flex h-full bg-gray-950">
            {/* Node Palette */}
            {!readonly && (
                <div className="p-4 border-r border-white/10">
                    <NodePalette onDragStart={onDragStart} />
                </div>
            )}

            {/* Canvas */}
            <div className="flex-1" ref={reactFlowWrapper}>
                <ReactFlow
                    nodes={nodes}
                    edges={edges}
                    onNodesChange={readonly ? undefined : onNodesChange}
                    onEdgesChange={readonly ? undefined : onEdgesChange}
                    onConnect={readonly ? undefined : onConnect}
                    onNodeClick={onNodeClick}
                    onPaneClick={onPaneClick}
                    onInit={setReactFlowInstance}
                    onDrop={readonly ? undefined : onDrop}
                    onDragOver={readonly ? undefined : onDragOver}
                    nodeTypes={nodeTypes}
                    fitView
                    snapToGrid
                    snapGrid={[15, 15]}
                    style={{ background: '#0a0a0f' }}
                >
                    <Controls
                        className="!bg-gray-900/95 !border-white/10 !rounded-lg"
                        showZoom
                        showFitView
                        showInteractive={!readonly}
                    />
                    <MiniMap
                        className="!bg-gray-900/95 !border-white/10 !rounded-lg"
                        maskColor="rgba(0, 0, 0, 0.8)"
                        nodeColor={(node) => nodeColors[node.data?.nodeType] || '#6366f1'}
                    />
                    <Background
                        variant={BackgroundVariant.Dots}
                        gap={20}
                        size={1}
                        color="#333"
                    />

                    {/* Toolbar */}
                    <Panel position="top-right" className="flex gap-2">
                        {!readonly && (
                            <>
                                <button
                                    onClick={handleSave}
                                    className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center gap-2"
                                >
                                    <span>💾</span> Save
                                </button>
                                <button
                                    className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium transition-colors flex items-center gap-2"
                                >
                                    <span>▶️</span> Test
                                </button>
                            </>
                        )}
                        <button
                            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg text-sm font-medium transition-colors flex items-center gap-2"
                        >
                            <span>📋</span> Export
                        </button>
                    </Panel>
                </ReactFlow>
            </div>

            {/* Property Panel */}
            {!readonly && (
                <div className="p-4 border-l border-white/10">
                    <PropertyPanel
                        selectedNode={selectedNode}
                        onUpdate={updateNodeData}
                        onDelete={deleteNode}
                    />
                </div>
            )}
        </div>
    );
}
