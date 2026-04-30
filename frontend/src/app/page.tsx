'use client';

import { useState } from 'react';
import Link from 'next/link';

// SVG Icons
const Icons = {
  logo: (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  arrow: (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M17 8l4 4m0 0l-4 4m4-4H3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  chartBar: (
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
  robot: (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="11" width="18" height="10" rx="2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="12" cy="5" r="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M12 7v4M8 16h.01M16 16h.01" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  news: (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1M19 8v10c0 1.1.9 2 2 2a2 2 0 01-2-2V8a2 2 0 012-2h0a2 2 0 012 2v8a2 2 0 01-2 2h-4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M7 8h6M7 12h6M7 16h4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  shield: (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  file: (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  check: (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M20 6L9 17l-5-5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  menu: (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M4 6h16M4 12h16M4 18h16" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
};

const features = [
  { icon: Icons.chartBar, title: 'Real-Time Market Data', desc: 'Access live stock quotes, historical data, and fundamentals from trusted sources.', color: '#38bdf8' },
  { icon: Icons.trendUp, title: 'Technical Analysis', desc: 'Automated RSI, MACD, Bollinger Bands, and 20+ technical indicators.', color: '#22c55e' },
  { icon: Icons.robot, title: 'AI Recommendations', desc: 'Get intelligent buy/sell/hold signals based on multi-factor analysis.', color: '#0ea5e9' },
  { icon: Icons.news, title: 'Sentiment Analysis', desc: 'Monitor news and social sentiment with real-time scoring.', color: '#f59e0b' },
  { icon: Icons.shield, title: 'Risk Assessment', desc: 'VaR, Sharpe ratio, volatility, and maximum drawdown analysis.', color: '#ef4444' },
  { icon: Icons.file, title: 'Automated Reports', desc: 'Generate professional PDF reports with charts and insights.', color: '#38bdf8' },
];

export default function Home() {
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  return (
    <div className="min-h-screen" style={{ background: '#000000' }}>
      {/* Navigation */}
      <nav style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        zIndex: 50,
        background: 'rgba(0, 0, 0, 0.9)',
        backdropFilter: 'blur(12px)',
        borderBottom: '1px solid rgba(255,255,255,0.06)'
      }}>
        <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '0 24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', height: '72px' }}>
            {/* Logo */}
            <Link href="/" style={{ display: 'flex', alignItems: 'center', gap: '12px', textDecoration: 'none' }}>
              <img
                src="/logo.png"
                alt="Stoicism Logo"
                style={{
                  width: '42px',
                  height: '42px',
                  borderRadius: '10px',
                  objectFit: 'contain'
                }}
              />
              <span style={{ fontSize: '15px', fontWeight: 700, color: 'white' }}>Stoicism</span>
            </Link>

            {/* Desktop Navigation */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <a href="#features" style={{ padding: '10px 16px', fontSize: '13px', color: '#94a3b8', textDecoration: 'none' }}>Features</a>
              <a href="#how-it-works" style={{ padding: '10px 16px', fontSize: '13px', color: '#94a3b8', textDecoration: 'none' }}>How It Works</a>
              <div style={{ width: '1px', height: '20px', background: 'rgba(255,255,255,0.1)', margin: '0 8px' }}></div>
              <Link href="/login" style={{ padding: '10px 16px', fontSize: '13px', color: '#e2e8f0', textDecoration: 'none' }}>Sign In</Link>
              <Link href="/register" className="btn btn-primary btn-sm" style={{ marginLeft: '8px' }}>Get Started</Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section style={{ paddingTop: '160px', paddingBottom: '100px', textAlign: 'center', position: 'relative' }}>
        {/* Background gradient */}
        <div style={{
          position: 'absolute',
          top: '20%',
          left: '50%',
          transform: 'translateX(-50%)',
          width: '600px',
          height: '600px',
          background: 'radial-gradient(circle, rgba(56, 189, 248, 0.12) 0%, transparent 70%)',
          pointerEvents: 'none'
        }}></div>

        <div style={{ maxWidth: '800px', margin: '0 auto', padding: '0 24px', position: 'relative', zIndex: 1 }}>
          {/* Badge */}
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '10px',
            padding: '10px 20px',
            borderRadius: '100px',
            background: 'rgba(56, 189, 248, 0.1)',
            border: '1px solid rgba(56, 189, 248, 0.2)',
            marginBottom: '32px'
          }}>
            <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#22c55e' }}></span>
            <span style={{ fontSize: '13px', color: '#7dd3fc' }}>AI-Powered Financial Analysis</span>
          </div>

          {/* Headline */}
          <h1 style={{ fontSize: 'clamp(40px, 8vw, 68px)', fontWeight: 800, lineHeight: 1.1, marginBottom: '24px', letterSpacing: '-0.02em' }}>
            <span style={{ color: 'white' }}>Intelligent</span>
            <br />
            <span className="text-gradient">Financial Analysis</span>
          </h1>

          {/* Subheadline */}
          <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: 1.7, marginBottom: '40px', maxWidth: '600px', margin: '0 auto 40px' }}>
            Harness the power of specialized AI agents to analyze stocks, track market sentiment,
            and generate comprehensive investment insights in seconds.
          </p>

          {/* CTAs */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '16px', justifyContent: 'center' }}>
            <Link href="/register" className="btn btn-primary btn-lg">
              Start Free Trial
              {Icons.arrow}
            </Link>
            <Link href="/login" className="btn btn-secondary btn-lg">
              Sign In
            </Link>
          </div>
        </div>

        {/* Dashboard Preview */}
        <div style={{ maxWidth: '1000px', margin: '80px auto 0', padding: '0 24px' }}>
          <div className="card" style={{ padding: '8px', borderRadius: '20px' }}>
            <div style={{
              borderRadius: '14px',
              background: 'linear-gradient(180deg, #0a0a0a 0%, #000 100%)',
              padding: '32px',
              minHeight: '400px'
            }}>
              {/* Mock Dashboard */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 280px', gap: '24px' }}>
                {/* Left - Chart Area */}
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <span style={{ fontSize: '13px', fontWeight: 700, color: 'white' }}>AAPL</span>
                        <span className="badge badge-success">↑ 2.34%</span>
                      </div>
                      <p style={{ color: '#64748b', fontSize: '13px', marginTop: '4px' }}>Apple Inc.</p>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '14px', fontWeight: 700, color: 'white' }}>$187.42</div>
                      <div style={{ color: '#22c55e', fontSize: '13px' }}>+$4.28 today</div>
                    </div>
                  </div>

                  {/* Chart Bars */}
                  <div style={{ display: 'flex', alignItems: 'flex-end', gap: '4px', height: '180px', paddingTop: '20px' }}>
                    {[35, 45, 38, 55, 48, 62, 58, 72, 65, 78, 70, 85, 80, 92, 88, 95].map((h, i) => (
                      <div
                        key={i}
                        style={{
                          flex: 1,
                          height: `${h}%`,
                          background: 'linear-gradient(180deg, #38bdf8 0%, #0ea5e9 100%)',
                          borderRadius: '4px 4px 0 0',
                          opacity: 0.8
                        }}
                      ></div>
                    ))}
                  </div>
                </div>

                {/* Right - Metrics */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div className="glass-card-subtle">
                    <p style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '6px' }}>AI Recommendation</p>
                    <p style={{ fontSize: '13px', fontWeight: 700, color: '#22c55e' }}>Strong Buy</p>
                  </div>
                  <div className="glass-card-subtle">
                    <p style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '6px' }}>Market Sentiment</p>
                    <p style={{ fontSize: '13px', fontWeight: 700, color: '#22c55e' }}>Bullish</p>
                  </div>
                  <div className="glass-card-subtle">
                    <p style={{ fontSize: '13px', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '6px' }}>Risk Level</p>
                    <p style={{ fontSize: '13px', fontWeight: 700, color: '#f59e0b' }}>Medium</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" style={{ padding: '100px 24px' }}>
        <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
          {/* Section Header */}
          <div style={{ textAlign: 'center', marginBottom: '64px' }}>
            <h2 style={{ fontSize: '14px', fontWeight: 700, color: 'white', marginBottom: '16px' }}>
              Powerful Features
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8', maxWidth: '500px', margin: '0 auto' }}>
              Our multi-agent AI system combines specialized agents to deliver comprehensive insights.
            </p>
          </div>

          {/* Feature Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '24px' }}>
            {features.map((feature, i) => (
              <div key={i} className="card card-hover">
                <div style={{
                  width: '56px',
                  height: '56px',
                  borderRadius: '14px',
                  background: `${feature.color}20`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  marginBottom: '20px',
                  color: feature.color
                }}>
                  {feature.icon}
                </div>
                <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '8px' }}>{feature.title}</h3>
                <p style={{ fontSize: '13px', color: '#94a3b8', lineHeight: 1.6 }}>{feature.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" style={{ padding: '100px 24px', background: 'rgba(56, 189, 248, 0.03)' }}>
        <div style={{ maxWidth: '1000px', margin: '0 auto' }}>
          <div style={{ textAlign: 'center', marginBottom: '64px' }}>
            <h2 style={{ fontSize: '14px', fontWeight: 700, color: 'white', marginBottom: '16px' }}>
              How It Works
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8' }}>
              Simple steps to get AI-powered financial insights
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '32px' }}>
            {[
              { step: '01', title: 'Enter Query', desc: 'Type any stock or financial question' },
              { step: '02', title: 'AI Processing', desc: 'Agents analyze data in parallel' },
              { step: '03', title: 'Data Synthesis', desc: 'Results are compiled and scored' },
              { step: '04', title: 'Get Insights', desc: 'View comprehensive analysis' },
            ].map((item, i) => (
              <div key={i} style={{ textAlign: 'center' }}>
                <div style={{
                  width: '64px',
                  height: '64px',
                  borderRadius: '16px',
                  background: 'linear-gradient(135deg, #38bdf8, #0ea5e9)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto 16px',
                  fontSize: '13px',
                  fontWeight: 700,
                  color: '#000',
                  boxShadow: '0 4px 20px rgba(56, 189, 248, 0.3)'
                }}>
                  {item.step}
                </div>
                <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'white', marginBottom: '8px' }}>{item.title}</h3>
                <p style={{ fontSize: '13px', color: '#64748b' }}>{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section style={{ padding: '100px 24px' }}>
        <div style={{ maxWidth: '700px', margin: '0 auto' }}>
          <div className="card" style={{ textAlign: 'center', padding: '64px 48px', background: 'linear-gradient(135deg, rgba(56, 189, 248, 0.1) 0%, rgba(14, 165, 233, 0.1) 100%)' }}>
            <h2 style={{ fontSize: '13px', fontWeight: 700, color: 'white', marginBottom: '16px' }}>
              Ready to Get Started?
            </h2>
            <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '32px' }}>
              Join thousands using AI-powered insights for smarter investing.
            </p>
            <Link href="/register" className="btn btn-primary btn-lg">
              Start Free Trial
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer style={{ borderTop: '1px solid rgba(255,255,255,0.06)', padding: '32px 24px' }}>
        <div style={{ maxWidth: '1200px', margin: '0 auto', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <img
              src="/logo.png"
              alt="Stoicism Logo"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                objectFit: 'contain'
              }}
            />
            <span style={{ fontWeight: 600, color: 'white' }}>Stoicism</span>
          </div>
          <p style={{ fontSize: '13px', color: '#64748b' }}>© 2026 Stoicism. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
}
