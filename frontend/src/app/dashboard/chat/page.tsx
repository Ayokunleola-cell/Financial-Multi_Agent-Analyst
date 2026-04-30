'use client';

import { useState, useRef, useEffect } from 'react';
import { formatCurrency, formatPercent } from '@/lib/utils';
import { query, marketData, type QueryResult, type PricePoint } from '@/lib/api';
import StockChart from '@/components/StockChart';
import ReactMarkdown from 'react-markdown';

interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    type?: 'text' | 'chart' | 'analysis' | 'error';
    data?: any;
    timestamp: Date;
}

const Icons = {
    send: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    bot: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M12 2a2 2 0 012 2v2a2 2 0 01-2 2 2 2 0 01-2-2V4a2 2 0 012-2z" />
            <path d="M12 22a2 2 0 012-2v-2a2 2 0 01-2-2 2 2 0 01-2 2v2a2 2 0 012 2z" />
            <path d="M2 12a2 2 0 012-2h2a2 2 0 012 2 2 2 0 01-2 2H4a2 2 0 01-2-2z" />
            <path d="M22 12a2 2 0 01-2-2h-2a2 2 0 01-2 2 2 2 0 012 2h2a2 2 0 012-2z" />
            <rect x="8" y="8" width="8" height="8" rx="2" />
        </svg>
    ),
    user: (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="12" cy="7" r="4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    chart: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 20V10M12 20V4M6 20v-6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
    trendUp: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M23 6l-9.5 9.5-5-5L1 18" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M17 6h6v6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    ),
};

// Extract ticker from message
function extractTicker(text: string): string | null {
    const tickerPatterns = [
        /\b([A-Z]{1,5})\b/g,  // Standard tickers
        /\$([A-Z]{1,5})\b/g,  // $AAPL format
    ];

    const commonTickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA', 'META', 'NFLX', 'AMD', 'INTC'];
    const lowerText = text.toLowerCase();

    // Check for company names
    const companyMap: Record<string, string> = {
        'apple': 'AAPL',
        'microsoft': 'MSFT',
        'google': 'GOOGL',
        'amazon': 'AMZN',
        'tesla': 'TSLA',
        'nvidia': 'NVDA',
        'meta': 'META',
        'facebook': 'META',
        'netflix': 'NFLX',
        'amd': 'AMD',
        'intel': 'INTC',
    };

    for (const [name, ticker] of Object.entries(companyMap)) {
        if (lowerText.includes(name)) {
            return ticker;
        }
    }

    // Check for direct ticker mentions
    for (const pattern of tickerPatterns) {
        const matches = text.match(pattern);
        if (matches) {
            for (const match of matches) {
                const ticker = match.replace('$', '');
                if (commonTickers.includes(ticker) || ticker.length >= 2) {
                    return ticker;
                }
            }
        }
    }

    return null;
}

export default function ChatPage() {
    const [input, setInput] = useState('');
    const [messages, setMessages] = useState<Message[]>([
        {
            id: '1',
            role: 'assistant',
            content: "Hello! I'm **Stoicism**, your Financial Analyst Supervisor. I can help you:\n\n• **Analyze stocks** - Get comprehensive analysis with technical indicators and recommendations\n• **Track market trends** - View real-time prices and historical charts\n• **Sentiment analysis** - Understand market sentiment from news\n\nTry asking about a stock like **AAPL**, **TSLA**, or **NVDA**!",
            timestamp: new Date()
        }
    ]);
    const [isTyping, setIsTyping] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSend = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || isTyping) return;

        const userMessage: Message = {
            id: Date.now().toString(),
            role: 'user',
            content: input,
            timestamp: new Date()
        };

        setMessages(prev => [...prev, userMessage]);
        setInput('');
        setIsTyping(true);

        try {
            const ticker = extractTicker(userMessage.content);

            if (ticker) {
                // Add thinking message
                const thinkingId = (Date.now() + 1).toString();
                setMessages(prev => [...prev, {
                    id: thinkingId,
                    role: 'assistant',
                    content: `Analyzing **${ticker}**... Fetching market data, running technical analysis, and checking sentiment.`,
                    timestamp: new Date()
                }]);

                // Fetch real data from backend
                const [analysisResult, historicalData] = await Promise.all([
                    query.execute({
                        query: userMessage.content,
                        ticker: ticker
                    }),
                    marketData.historical(ticker, '1mo', '1d').catch(() => null)
                ]);

                // Transform historical data for chart
                let chartData: { date: string; price: number }[] = [];
                if (historicalData?.data) {
                    chartData = historicalData.data.map((point: PricePoint) => ({
                        date: new Date(point.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
                        price: point.close
                    }));
                }

                // Build response message
                const quote = analysisResult.market_data?.quote;
                const change = quote?.previous_close
                    ? ((quote.price - quote.previous_close) / quote.previous_close) * 100
                    : 0;

                // Remove thinking message and add real response
                setMessages(prev => prev.filter(m => m.id !== thinkingId).concat({
                    id: (Date.now() + 2).toString(),
                    role: 'assistant',
                    content: analysisResult.summary || `Analysis complete for ${ticker}.`,
                    type: 'chart',
                    data: {
                        ticker: ticker,
                        chartData: chartData,
                        price: quote?.price || 0,
                        change: change,
                        analysis: analysisResult.analysis,
                        sentiment: analysisResult.sentiment,
                        quote: quote
                    },
                    timestamp: new Date()
                }));
            } else {
                // General query without specific ticker
                const responseMessage: Message = {
                    id: (Date.now() + 1).toString(),
                    role: 'assistant',
                    content: "I can help you analyze specific stocks! Please mention a **ticker symbol** (like AAPL, TSLA, NVDA) or a **company name** (like Apple, Tesla, Nvidia) in your question.\n\n**Example queries:**\n• \"Analyze AAPL\"\n• \"What's the outlook for Tesla?\"\n• \"Show me NVDA chart\"\n• \"Is Microsoft a good buy?\"",
                    timestamp: new Date()
                };
                setMessages(prev => [...prev, responseMessage]);
            }
        } catch (error: any) {
            const errorMessage: Message = {
                id: (Date.now() + 1).toString(),
                role: 'assistant',
                content: `I encountered an error: ${error.message || 'Unable to process your request'}. Please try again or check if the backend server is running.`,
                type: 'error',
                timestamp: new Date()
            };
            setMessages(prev => [...prev, errorMessage]);
        } finally {
            setIsTyping(false);
        }
    };

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 140px)', maxWidth: '900px', margin: '0 auto' }}>
            {/* Header */}
            <div style={{ marginBottom: '24px', textAlign: 'center' }}>
                <h1 style={{ fontSize: '24px', fontWeight: 700, color: 'white', marginBottom: '8px' }}>Stoicism</h1>
                <p style={{ fontSize: '14px', color: '#94a3b8' }}>Powered by Multi-Agent System</p>
            </div>

            {/* Chat Area */}
            <div style={{
                flex: 1,
                overflowY: 'auto',
                padding: '20px',
                display: 'flex',
                flexDirection: 'column',
                gap: '24px',
                background: 'rgba(255,255,255,0.02)',
                borderRadius: '16px',
                border: '1px solid rgba(255,255,255,0.06)',
                marginBottom: '20px'
            }}>
                {messages.map((msg) => (
                    <div key={msg.id} style={{
                        display: 'flex',
                        gap: '16px',
                        alignItems: 'flex-start',
                        flexDirection: msg.role === 'user' ? 'row-reverse' : 'row'
                    }}>
                        {/* Avatar */}
                        <div style={{
                            width: '36px',
                            height: '36px',
                            borderRadius: '10px',
                            background: msg.role === 'assistant' ? 'linear-gradient(135deg, #38bdf8, #0ea5e9)' : '#334155',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: msg.role === 'assistant' ? '#000' : '#fff',
                            flexShrink: 0
                        }}>
                            {msg.role === 'assistant' ? Icons.bot : Icons.user}
                        </div>

                        {/* Message Content */}
                        <div style={{
                            maxWidth: '80%',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '12px'
                        }}>
                            <div style={{
                                padding: '16px',
                                borderRadius: '16px',
                                background: msg.type === 'error'
                                    ? 'rgba(239, 68, 68, 0.15)'
                                    : msg.role === 'assistant'
                                        ? 'rgba(255,255,255,0.05)'
                                        : '#0ea5e9',
                                color: msg.type === 'error' ? '#fca5a5' : msg.role === 'assistant' ? '#e2e8f0' : '#fff',
                                border: msg.role === 'assistant' ? '1px solid rgba(255,255,255,0.1)' : 'none',
                                fontSize: '14px',
                                lineHeight: '1.6'
                            }}>
                                <ReactMarkdown
                                    components={{
                                        strong: ({ children }) => <strong style={{ color: '#38bdf8', fontWeight: 600 }}>{children}</strong>,
                                        p: ({ children }) => <p style={{ margin: '0 0 8px 0' }}>{children}</p>,
                                        ul: ({ children }) => <ul style={{ margin: '8px 0', paddingLeft: '20px' }}>{children}</ul>,
                                        li: ({ children }) => <li style={{ marginBottom: '4px' }}>{children}</li>,
                                    }}
                                >
                                    {msg.content}
                                </ReactMarkdown>
                            </div>

                            {/* Chart Attachment */}
                            {msg.type === 'chart' && msg.data && (
                                <div className="animate-fade-in" style={{
                                    background: '#000',
                                    border: '1px solid rgba(255,255,255,0.1)',
                                    borderRadius: '16px',
                                    padding: '20px',
                                    marginTop: '8px'
                                }}>
                                    {/* Stock Header */}
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                                        <div>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                                <span style={{ fontSize: '18px', fontWeight: 700, color: 'white' }}>{msg.data.ticker}</span>
                                                <span style={{
                                                    padding: '4px 8px',
                                                    borderRadius: '6px',
                                                    fontSize: '12px',
                                                    fontWeight: 600,
                                                    background: msg.data.change >= 0 ? 'rgba(34, 197, 94, 0.2)' : 'rgba(239, 68, 68, 0.2)',
                                                    color: msg.data.change >= 0 ? '#22c55e' : '#ef4444'
                                                }}>
                                                    {msg.data.change >= 0 ? '↑' : '↓'} {Math.abs(msg.data.change).toFixed(2)}%
                                                </span>
                                            </div>
                                            <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                                                {msg.data.quote?.name || 'Stock'}
                                            </div>
                                        </div>
                                        <div style={{ textAlign: 'right' }}>
                                            <div style={{ fontSize: '20px', fontWeight: 700, color: 'white' }}>{formatCurrency(msg.data.price)}</div>
                                            <div style={{ fontSize: '12px', color: '#64748b' }}>Current Price</div>
                                        </div>
                                    </div>

                                    {/* Chart */}
                                    {msg.data.chartData && msg.data.chartData.length > 0 && (
                                        <StockChart
                                            data={msg.data.chartData}
                                            color={msg.data.change >= 0 ? '#22c55e' : '#ef4444'}
                                        />
                                    )}

                                    {/* Quick Stats */}
                                    {msg.data.quote && (
                                        <div style={{
                                            display: 'grid',
                                            gridTemplateColumns: 'repeat(4, 1fr)',
                                            gap: '12px',
                                            marginTop: '20px',
                                            paddingTop: '16px',
                                            borderTop: '1px solid rgba(255,255,255,0.1)'
                                        }}>
                                            <div style={{ textAlign: 'center' }}>
                                                <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Open</div>
                                                <div style={{ fontSize: '13px', color: '#fff', fontWeight: 500, marginTop: '4px' }}>
                                                    {formatCurrency(msg.data.quote.open)}
                                                </div>
                                            </div>
                                            <div style={{ textAlign: 'center' }}>
                                                <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>High</div>
                                                <div style={{ fontSize: '13px', color: '#22c55e', fontWeight: 500, marginTop: '4px' }}>
                                                    {formatCurrency(msg.data.quote.day_high)}
                                                </div>
                                            </div>
                                            <div style={{ textAlign: 'center' }}>
                                                <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Low</div>
                                                <div style={{ fontSize: '13px', color: '#ef4444', fontWeight: 500, marginTop: '4px' }}>
                                                    {formatCurrency(msg.data.quote.day_low)}
                                                </div>
                                            </div>
                                            <div style={{ textAlign: 'center' }}>
                                                <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>Volume</div>
                                                <div style={{ fontSize: '13px', color: '#fff', fontWeight: 500, marginTop: '4px' }}>
                                                    {(msg.data.quote.volume / 1000000).toFixed(1)}M
                                                </div>
                                            </div>
                                        </div>
                                    )}

                                    {/* Recommendation Badge */}
                                    {msg.data.analysis?.recommendation && (
                                        <div style={{
                                            marginTop: '16px',
                                            padding: '12px',
                                            borderRadius: '10px',
                                            background: msg.data.analysis.recommendation.recommendation?.toLowerCase().includes('buy')
                                                ? 'rgba(34, 197, 94, 0.15)'
                                                : msg.data.analysis.recommendation.recommendation?.toLowerCase().includes('sell')
                                                    ? 'rgba(239, 68, 68, 0.15)'
                                                    : 'rgba(245, 158, 11, 0.15)',
                                            display: 'flex',
                                            justifyContent: 'space-between',
                                            alignItems: 'center'
                                        }}>
                                            <div>
                                                <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase' }}>AI Recommendation</div>
                                                <div style={{
                                                    fontSize: '14px',
                                                    fontWeight: 700,
                                                    marginTop: '4px',
                                                    color: msg.data.analysis.recommendation.recommendation?.toLowerCase().includes('buy')
                                                        ? '#22c55e'
                                                        : msg.data.analysis.recommendation.recommendation?.toLowerCase().includes('sell')
                                                            ? '#ef4444'
                                                            : '#f59e0b'
                                                }}>
                                                    {msg.data.analysis.recommendation.recommendation}
                                                </div>
                                            </div>
                                            <div style={{ textAlign: 'right' }}>
                                                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Confidence</div>
                                                <div style={{ fontSize: '14px', fontWeight: 600, color: '#fff' }}>
                                                    {msg.data.analysis.recommendation.confidence}
                                                </div>
                                            </div>
                                        </div>
                                    )}
                                </div>
                            )}

                            <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px', textAlign: msg.role === 'user' ? 'right' : 'left' }}>
                                {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </div>
                        </div>
                    </div>
                ))}

                {isTyping && (
                    <div style={{ display: 'flex', gap: '16px', alignItems: 'flex-start' }}>
                        <div style={{
                            width: '36px',
                            height: '36px',
                            borderRadius: '10px',
                            background: 'linear-gradient(135deg, #38bdf8, #0ea5e9)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: '#000'
                        }}>
                            {Icons.bot}
                        </div>
                        <div style={{
                            padding: '16px',
                            borderRadius: '16px',
                            background: 'rgba(255,255,255,0.05)',
                            border: '1px solid rgba(255,255,255,0.1)',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '4px'
                        }}>
                            <div className="animate-bounce" style={{ width: '6px', height: '6px', background: '#94a3b8', borderRadius: '50%', animationDelay: '0ms' }}></div>
                            <div className="animate-bounce" style={{ width: '6px', height: '6px', background: '#94a3b8', borderRadius: '50%', animationDelay: '150ms' }}></div>
                            <div className="animate-bounce" style={{ width: '6px', height: '6px', background: '#94a3b8', borderRadius: '50%', animationDelay: '300ms' }}></div>
                        </div>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            {/* Quick Actions */}
            <div style={{
                display: 'flex',
                gap: '8px',
                marginBottom: '12px',
                flexWrap: 'wrap',
                justifyContent: 'center'
            }}>
                {['Analyze AAPL', 'Show TSLA chart', 'NVDA outlook', 'MSFT analysis'].map((suggestion) => (
                    <button
                        key={suggestion}
                        onClick={() => {
                            setInput(suggestion);
                        }}
                        style={{
                            padding: '8px 14px',
                            borderRadius: '20px',
                            background: 'rgba(255,255,255,0.05)',
                            border: '1px solid rgba(255,255,255,0.1)',
                            color: '#94a3b8',
                            fontSize: '13px',
                            cursor: 'pointer',
                            transition: 'all 0.2s'
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = 'rgba(56, 189, 248, 0.1)';
                            e.currentTarget.style.borderColor = '#38bdf8';
                            e.currentTarget.style.color = '#38bdf8';
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'rgba(255,255,255,0.05)';
                            e.currentTarget.style.borderColor = 'rgba(255,255,255,0.1)';
                            e.currentTarget.style.color = '#94a3b8';
                        }}
                    >
                        {suggestion}
                    </button>
                ))}
            </div>

            {/* Input Area */}
            <form onSubmit={handleSend} style={{ position: 'relative' }}>
                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Ask about a stock, market trend, or financial report..."
                    disabled={isTyping}
                    style={{
                        width: '100%',
                        padding: '16px 50px 16px 20px',
                        borderRadius: '12px',
                        background: 'rgba(255,255,255,0.05)',
                        border: '1px solid rgba(255,255,255,0.1)',
                        color: 'white',
                        fontSize: '14px',
                        outline: 'none',
                        transition: 'all 0.2s',
                        opacity: isTyping ? 0.6 : 1
                    }}
                    onFocus={(e) => e.currentTarget.style.borderColor = '#38bdf8'}
                    onBlur={(e) => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.1)'}
                />
                <button
                    type="submit"
                    disabled={!input.trim() || isTyping}
                    style={{
                        position: 'absolute',
                        right: '12px',
                        top: '50%',
                        transform: 'translateY(-50%)',
                        background: input.trim() && !isTyping ? '#0ea5e9' : 'transparent',
                        border: 'none',
                        borderRadius: '8px',
                        width: '32px',
                        height: '32px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: input.trim() && !isTyping ? 'white' : '#64748b',
                        cursor: input.trim() && !isTyping ? 'pointer' : 'default',
                        transition: 'all 0.2s'
                    }}
                >
                    {Icons.send}
                </button>
            </form>
        </div>
    );
}
