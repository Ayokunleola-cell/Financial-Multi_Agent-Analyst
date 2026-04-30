'use client';

import { useState, useEffect, useRef } from 'react';
import { getToken } from '@/lib/api';

// Icons
const Icons = {
    upload: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="17 8 12 3 7 8" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="3" x2="12" y2="15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    file: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="13 2 13 9 20 9" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    filter: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    refresh: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 4v6h-6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M1 20v-6h6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trash: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="3 6 5 6 21 6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    check: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="20 6 9 17 4 12" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    clock: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="12 6 12 12 16 14" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    alertCircle: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="8" x2="12" y2="12" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="16" x2="12.01" y2="16" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    download: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" strokeLinecap="round" strokeLinejoin="round" />
            <polyline points="7 10 12 15 17 10" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="12" y1="15" x2="12" y2="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
};

interface Document {
    id: number;
    filename: string;
    document_type: string;
    file_size: number;
    status: string;
    processing_status: string | null;
    extracted_data: Record<string, unknown> | null;
    created_at: string;
    processed_at: string | null;
}

const typeIcons: Record<string, string> = {
    invoice: '📄',
    receipt: '🧾',
    bank_statement: '🏦',
    contract: '📝',
    pdf: '📕',
    image: '🖼️',
    csv: '📊',
    spreadsheet: '📈',
    other: '📁',
};

const statusBadges: Record<string, string> = {
    pending: 'badge-warning',
    processing: 'badge-info',
    completed: 'badge-success',
    needs_review: 'badge-danger',
    failed: 'badge-danger',
};

export default function DocumentsPage() {
    const [documents, setDocuments] = useState<Document[]>([]);
    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);
    const [filter, setFilter] = useState({
        type: '',
        status: '',
    });
    const [selectedDocument, setSelectedDocument] = useState<Document | null>(null);
    const [processingDoc, setProcessingDoc] = useState<number | null>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        fetchDocuments();
    }, [filter]);

    const fetchDocuments = async () => {
        setLoading(true);
        try {
            const token = getToken();
            if (!token) return;

            const params = new URLSearchParams();
            if (filter.type) params.append('document_type', filter.type);
            if (filter.status) params.append('status', filter.status);

            const response = await fetch(`/api/v1/documents?${params}`, {
                headers: { Authorization: `Bearer ${token}` },
            });

            if (response.ok) {
                const data = await response.json();
                setDocuments(data.items);
            }
        } catch (error) {
            console.error('Failed to fetch documents:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = e.target.files;
        if (!files || files.length === 0) return;

        setUploading(true);

        try {
            const token = getToken();
            if (!token) return;

            for (const file of Array.from(files)) {
                const formData = new FormData();
                formData.append('file', file);
                formData.append('process_immediately', 'false');

                // Detect category from filename
                const lowerName = file.name.toLowerCase();
                if (lowerName.includes('invoice')) {
                    formData.append('document_category', 'invoice');
                } else if (lowerName.includes('receipt')) {
                    formData.append('document_category', 'receipt');
                } else if (lowerName.includes('statement')) {
                    formData.append('document_category', 'bank_statement');
                } else {
                    formData.append('document_category', 'general');
                }

                await fetch(`/api/v1/documents/upload`, {
                    method: 'POST',
                    headers: { Authorization: `Bearer ${token}` },
                    body: formData,
                });
            }

            fetchDocuments();
        } catch (error) {
            console.error('Upload failed:', error);
        } finally {
            setUploading(false);
            if (fileInputRef.current) {
                fileInputRef.current.value = '';
            }
        }
    };

    const handleProcessDocument = async (docId: number, agentName: string) => {
        setProcessingDoc(docId);
        try {
            const token = getToken();
            if (!token) return;

            await fetch(`/api/v1/documents/${docId}/process`, {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ agent_name: agentName }),
            });

            fetchDocuments();
        } catch (error) {
            console.error('Processing failed:', error);
        } finally {
            setProcessingDoc(null);
        }
    };

    const handleDeleteDocument = async (docId: number) => {
        if (!confirm('Are you sure you want to delete this document?')) return;

        try {
            const token = getToken();
            if (!token) return;

            await fetch(`/api/v1/documents/${docId}`, {
                method: 'DELETE',
                headers: { Authorization: `Bearer ${token}` },
            });

            fetchDocuments();
            if (selectedDocument?.id === docId) {
                setSelectedDocument(null);
            }
        } catch (error) {
            console.error('Delete failed:', error);
        }
    };

    const formatFileSize = (bytes: number) => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const formatDate = (dateString: string) => {
        return new Date(dateString).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
        });
    };

    return (
        <div className="animate-fade-in">
            {/* Page Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
                <div>
                    <h1 style={{ fontSize: '14px', fontWeight: 800, color: 'white', margin: 0, letterSpacing: '-0.02em' }}>Documents</h1>
                    <p style={{ fontSize: '13px', color: '#94a3b8', marginTop: '6px' }}>Manage and process financial documents</p>
                </div>
                <div>
                    <input
                        type="file"
                        ref={fileInputRef}
                        onChange={handleFileUpload}
                        multiple
                        accept=".pdf,.png,.jpg,.jpeg,.csv,.xlsx,.xls"
                        style={{ display: 'none' }}
                    />
                    <button
                        onClick={() => fileInputRef.current?.click()}
                        disabled={uploading}
                        className="btn btn-primary"
                    >
                        {uploading ? (
                            <>
                                <span className="animate-spin" style={{ marginRight: '8px' }}>{Icons.refresh}</span>
                                Uploading...
                            </>
                        ) : (
                            <>
                                {Icons.upload}
                                Upload Documents
                            </>
                        )}
                    </button>
                </div>
            </div>

            {/* Upload Zone */}
            <div
                className="card"
                style={{
                    border: '1px dashed var(--color-border)',
                    background: 'rgba(255, 255, 255, 0.02)',
                    textAlign: 'center',
                    padding: '48px',
                    marginBottom: '32px',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease'
                }}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => { e.preventDefault(); e.currentTarget.style.borderColor = '#38bdf8'; e.currentTarget.style.background = 'rgba(56, 189, 248, 0.05)'; }}
                onDragLeave={(e) => { e.preventDefault(); e.currentTarget.style.borderColor = 'var(--color-border)'; e.currentTarget.style.background = 'rgba(255, 255, 255, 0.02)'; }}
                onDrop={(e) => {
                    e.preventDefault();
                    e.currentTarget.style.borderColor = 'var(--color-border)';
                    e.currentTarget.style.background = 'rgba(255, 255, 255, 0.02)';
                    const dt = e.dataTransfer;
                    if (dt.files) {
                        const input = fileInputRef.current;
                        if (input) {
                            input.files = dt.files;
                            handleFileUpload({ target: input } as any);
                        }
                    }
                }}
            >
                <div style={{ color: '#64748b', marginBottom: '16px' }}>{Icons.upload}</div>
                <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'white', marginBottom: '8px' }}>Drop files here or click to upload</h3>
                <p style={{ fontSize: '13px', color: '#94a3b8' }}>Supports PDF, PNG, JPG, CSV, XLSX (max 50MB)</p>
            </div>

            {/* Main Content Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '24px' }}>

                {/* Documents List */}
                <div style={{ gridColumn: 'span 12', '@media (min-width: 1024px)': { gridColumn: 'span 8' } }} className="lg:col-span-8">
                    <div style={{ display: 'flex', gap: '12px', marginBottom: '16px', flexWrap: 'wrap' }}>
                        <select
                            value={filter.type}
                            onChange={(e) => setFilter({ ...filter, type: e.target.value })}
                            className="input"
                            style={{ width: 'auto' }}
                        >
                            <option value="">All Types</option>
                            <option value="invoice">Invoices</option>
                            <option value="receipt">Receipts</option>
                            <option value="bank_statement">Bank Statements</option>
                            <option value="pdf">PDFs</option>
                            <option value="image">Images</option>
                            <option value="spreadsheet">Spreadsheets</option>
                        </select>

                        <select
                            value={filter.status}
                            onChange={(e) => setFilter({ ...filter, status: e.target.value })}
                            className="input"
                            style={{ width: 'auto' }}
                        >
                            <option value="">All Statuses</option>
                            <option value="pending">Pending</option>
                            <option value="processing">Processing</option>
                            <option value="completed">Completed</option>
                            <option value="needs_review">Needs Review</option>
                            <option value="failed">Failed</option>
                        </select>
                        <button onClick={fetchDocuments} className="btn btn-secondary btn-sm" style={{ marginLeft: 'auto' }}>
                            {Icons.refresh}
                        </button>
                    </div>

                    {loading ? (
                        <div className="card" style={{ padding: '48px', textAlign: 'center', color: '#64748b' }}>Loading documents...</div>
                    ) : documents.length === 0 ? (
                        <div className="empty-state">
                            <div className="empty-state-icon">{Icons.file}</div>
                            <h3 className="empty-state-title">No documents yet</h3>
                            <p className="empty-state-description">Upload your first document to get started.</p>
                        </div>
                    ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                            {documents.map((doc) => (
                                <div
                                    key={doc.id}
                                    onClick={() => setSelectedDocument(doc)}
                                    className={`card card-hover ${selectedDocument?.id === doc.id ? 'border-primary' : ''}`}
                                    style={{
                                        cursor: 'pointer',
                                        borderLeft: selectedDocument?.id === doc.id ? '4px solid #38bdf8' : '1px solid var(--color-border)',
                                        display: 'flex', alignItems: 'center', justifyContent: 'space-between'
                                    }}
                                >
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                                        <div style={{ fontSize: '24px' }}>{typeIcons[doc.document_type] || '📁'}</div>
                                        <div>
                                            <h4 style={{ fontSize: '14px', fontWeight: 600, color: 'white', margin: 0 }}>{doc.filename}</h4>
                                            <div style={{ fontSize: '12px', color: '#64748b', marginTop: '4px' }}>
                                                {formatFileSize(doc.file_size)} • {formatDate(doc.created_at)}
                                            </div>
                                        </div>
                                    </div>
                                    <span className={`badge ${statusBadges[doc.processing_status || 'pending'] || 'badge-neutral'}`}>
                                        {doc.processing_status || 'pending'}
                                    </span>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Detail Panel */}
                <div style={{ gridColumn: 'span 12', '@media (min-width: 1024px)': { gridColumn: 'span 4' } }} className="lg:col-span-4">
                    <div className="card" style={{ position: 'sticky', top: '24px' }}>
                        {selectedDocument ? (
                            <>
                                <div style={{ paddingBottom: '16px', borderBottom: '1px solid var(--color-border)', marginBottom: '16px' }}>
                                    <div style={{ fontSize: '48px', textAlign: 'center', marginBottom: '16px' }}>
                                        {typeIcons[selectedDocument.document_type] || '📁'}
                                    </div>
                                    <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'white', textAlign: 'center', wordBreak: 'break-all' }}>
                                        {selectedDocument.filename}
                                    </h3>
                                </div>

                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
                                    <div className="metric-card" style={{ padding: '12px', textAlign: 'center' }}>
                                        <div className="metric-label" style={{ marginBottom: '4px' }}>Size</div>
                                        <div style={{ fontSize: '14px', fontWeight: 600, color: 'white' }}>{formatFileSize(selectedDocument.file_size)}</div>
                                    </div>
                                    <div className="metric-card" style={{ padding: '12px', textAlign: 'center' }}>
                                        <div className="metric-label" style={{ marginBottom: '4px' }}>Type</div>
                                        <div style={{ fontSize: '14px', fontWeight: 600, color: 'white', textTransform: 'capitalize' }}>{selectedDocument.document_type}</div>
                                    </div>
                                </div>

                                {selectedDocument.extracted_data && Object.keys(selectedDocument.extracted_data).length > 0 && (
                                    <div style={{ marginBottom: '24px' }}>
                                        <p className="text-xs text-muted uppercase tracking-wider mb-2" style={{ fontWeight: 600 }}>Extracted Data</p>
                                        <div className="scrollable" style={{ maxHeight: '200px', background: '#000', borderRadius: '8px', padding: '12px' }}>
                                            <pre style={{ fontSize: '11px', color: '#cbd5e1', fontFamily: 'monospace' }}>
                                                {JSON.stringify(selectedDocument.extracted_data, null, 2)}
                                            </pre>
                                        </div>
                                    </div>
                                )}

                                <div style={{ display: 'grid', gap: '8px' }}>
                                    {selectedDocument.processing_status === 'pending' && (
                                        <>
                                            <p className="text-xs text-muted uppercase tracking-wider mt-4" style={{ fontWeight: 600 }}>Process As</p>
                                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                                                <button
                                                    onClick={() => handleProcessDocument(selectedDocument.id, 'InvoiceProcessingAgent')}
                                                    disabled={processingDoc === selectedDocument.id}
                                                    className="btn btn-secondary btn-sm"
                                                >
                                                    📄 Invoice
                                                </button>
                                                <button
                                                    onClick={() => handleProcessDocument(selectedDocument.id, 'ExpenseManagementAgent')}
                                                    disabled={processingDoc === selectedDocument.id}
                                                    className="btn btn-secondary btn-sm"
                                                >
                                                    🧾 Expense
                                                </button>
                                            </div>
                                        </>
                                    )}

                                    <button className="btn btn-secondary" style={{ marginTop: '16px' }}>
                                        {Icons.download} Download
                                    </button>

                                    <button
                                        onClick={() => handleDeleteDocument(selectedDocument.id)}
                                        className="btn btn-secondary"
                                        style={{ color: '#ef4444', borderColor: 'rgba(239, 68, 68, 0.3)' }}
                                    >
                                        {Icons.trash} Delete
                                    </button>
                                </div>
                            </>
                        ) : (
                            <div className="empty-state" style={{ padding: '64px 24px' }}>
                                <div className="empty-state-icon">{Icons.file}</div>
                                <p className="empty-state-description">Select a document to view details</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
