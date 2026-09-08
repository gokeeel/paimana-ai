import React, { useState, useRef, useEffect, useCallback } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// ── Suggested questions per page context ─────────────────────────────────────
const SUGGESTIONS = {
  overview: [
    'How many projects are at high risk this month?',
    'Which ministry has the most red-tier projects?',
    'What is the total revised cost of the portfolio?',
    'Which sector has deteriorated the most?',
  ],
  projects: [
    'Which projects have the highest cost escalation?',
    'List all stalled projects in the Railways sector.',
    'What is the average physical progress?',
    'Which states have the most delayed projects?',
  ],
  alerts: [
    'Which projects need immediate escalation?',
    'How many projects became stalled this month?',
    'What are the top reasons for cost escalation?',
    'Show rapidly deteriorating projects in Roads.',
  ],
  analytics: [
    'Which sector has the highest risk concentration?',
    'What percentage of projects are past their deadline?',
    'How has portfolio risk changed over 6 months?',
    'What is the expenditure gap vs revised cost?',
  ],
  'ai-insights': [
    'What are the strongest predictors of time overrun?',
    'How accurate is the cost overrun model?',
    'What does CUF signal percentage mean?',
    'Explain slip probability vs risk score.',
  ],
};

// ── Markdown-lite renderer (bold, code, bullet lists) ─────────────────────────
function MsgContent({ text }) {
  const lines = text.split('\n');
  return (
    <div style={{ fontSize: 12.5, lineHeight: 1.65, color: 'var(--text-body)' }}>
      {lines.map((line, i) => {
        // bullet
        if (line.match(/^[-*•]\s/)) {
          return (
            <div key={i} style={{ display: 'flex', gap: 6, marginBottom: 2 }}>
              <span style={{ color: 'var(--brand-navy)', marginTop: 1 }}>•</span>
              <span dangerouslySetInnerHTML={{ __html: renderInline(line.slice(2)) }} />
            </div>
          );
        }
        if (line.trim() === '') return <div key={i} style={{ height: 6 }} />;
        return (
          <div key={i} style={{ marginBottom: 2 }}
            dangerouslySetInnerHTML={{ __html: renderInline(line) }} />
        );
      })}
    </div>
  );
}

function renderInline(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`(.+?)`/g, '<code style="background:#f0f4ff;padding:1px 5px;border-radius:3px;font-size:11px;color:#1a3a6b">$1</code>')
    .replace(/₹/g, '₹');
}

// ── Typing indicator ──────────────────────────────────────────────────────────
function TypingDots() {
  return (
    <div style={{ display: 'flex', gap: 4, padding: '8px 12px', alignItems: 'center' }}>
      {[0, 1, 2].map(i => (
        <span key={i} style={{
          width: 7, height: 7, borderRadius: '50%', background: 'var(--brand-navy)',
          animation: 'paimana-dot-bounce 1.2s infinite',
          animationDelay: `${i * 0.2}s`, display: 'inline-block',
        }} />
      ))}
    </div>
  );
}

// ── Main ChatBot component ────────────────────────────────────────────────────
export default function ChatBot({ activePage = 'overview', projectUid = null }) {
  const [open, setOpen] = useState(false);
  const [minimised, setMinimised] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Namaste! I\'m your **PAIMANA-AI Assistant**.\n\nI have live access to the portfolio data. Ask me anything about project risks, cost overruns, delays, alerts, or model performance.',
    },
  ]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [unread, setUnread] = useState(0);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);
  const abortRef = useRef(null);

  const suggestions = SUGGESTIONS[activePage] || SUGGESTIONS.overview;

  // Auto-scroll to bottom on new message
  useEffect(() => {
    if (open && !minimised) {
      bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, open, minimised]);

  // Focus input when opened
  useEffect(() => {
    if (open && !minimised) {
      setTimeout(() => inputRef.current?.focus(), 150);
    }
  }, [open, minimised]);

  // Track unread when closed
  useEffect(() => {
    if (!open) {
      const lastMsg = messages[messages.length - 1];
      if (lastMsg?.role === 'assistant' && messages.length > 1) {
        setUnread(u => u + 1);
      }
    }
  }, [messages]);

  const handleOpen = () => {
    setOpen(true);
    setMinimised(false);
    setUnread(0);
  };

  const sendMessage = useCallback(async (text) => {
    const trimmed = (text || input).trim();
    if (!trimmed || streaming) return;

    const userMsg = { role: 'user', content: trimmed };
    const updatedMessages = [...messages, userMsg];
    setMessages(updatedMessages);
    setInput('');
    setStreaming(true);

    // Placeholder assistant message we'll stream into
    setMessages(prev => [...prev, { role: 'assistant', content: '', _streaming: true }]);

    try {
      const controller = new AbortController();
      abortRef.current = controller;

      const res = await fetch(`${API_BASE}/api/chat/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          messages: updatedMessages.map(m => ({ role: m.role, content: m.content })),
          project_uid: projectUid,
          page_context: activePage,
        }),
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') break;
            try {
              const parsed = JSON.parse(data);
              if (parsed.content) {
                accumulated += parsed.content;
                setMessages(prev => {
                  const next = [...prev];
                  next[next.length - 1] = { role: 'assistant', content: accumulated, _streaming: true };
                  return next;
                });
              }
            } catch { /* ignore parse errors */ }
          }
        }
      }

      // Finalise — remove streaming flag
      setMessages(prev => {
        const next = [...prev];
        next[next.length - 1] = { role: 'assistant', content: accumulated };
        return next;
      });
    } catch (err) {
      if (err.name !== 'AbortError') {
        setMessages(prev => {
          const next = [...prev];
          next[next.length - 1] = {
            role: 'assistant',
            content: 'Sorry, I could not reach the backend. Please ensure the backend is running and GROQ_API_KEY is set in backend/.env',
          };
          return next;
        });
      }
    } finally {
      setStreaming(false);
    }
  }, [input, messages, streaming, projectUid]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = () => {
    if (streaming) abortRef.current?.abort();
    setMessages([{
      role: 'assistant',
      content: 'Chat cleared. How can I help you?',
    }]);
    setStreaming(false);
  };

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <>
      {/* CSS keyframes injected once */}
      <style>{`
        @keyframes paimana-dot-bounce {
          0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
          40% { transform: scale(1); opacity: 1; }
        }
        @keyframes paimana-pop-in {
          from { opacity: 0; transform: scale(0.85) translateY(16px); }
          to   { opacity: 1; transform: scale(1) translateY(0); }
        }
        @keyframes paimana-fab-pulse {
          0%   { box-shadow: 0 0 0 0 rgba(13,37,87,0.4); }
          70%  { box-shadow: 0 0 0 10px rgba(13,37,87,0); }
          100% { box-shadow: 0 0 0 0 rgba(13,37,87,0); }
        }
        .paimana-fab:hover { transform: scale(1.08) !important; }
        .paimana-send-btn:hover { background: #1a3a6b !important; }
        .paimana-suggestion:hover { background: #e8edf7 !important; }
        .paimana-msg-user { background: var(--brand-navy) !important; color: #fff !important; }
        .paimana-msg-assistant { background: #f4f6fb !important; }
      `}</style>

      {/* ── Floating Action Button ─────────────────────────────────────────── */}
      {!open && (
        <button
          className="paimana-fab"
          onClick={handleOpen}
          title="Ask PAIMANA Assistant"
          style={{
            position: 'fixed', bottom: 28, right: 28, zIndex: 9999,
            width: 56, height: 56, borderRadius: '50%',
            background: 'var(--brand-navy)', border: 'none', cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 4px 20px rgba(13,37,87,0.45)',
            transition: 'transform 0.2s ease',
            animation: 'paimana-fab-pulse 2.5s infinite',
          }}
        >
          {/* Bot icon */}
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <rect x="3" y="11" width="18" height="10" rx="2" />
            <circle cx="12" cy="5" r="2" />
            <line x1="12" y1="7" x2="12" y2="11" />
            <line x1="8" y1="15" x2="8" y2="15" strokeWidth="2.5" />
            <line x1="12" y1="15" x2="12" y2="15" strokeWidth="2.5" />
            <line x1="16" y1="15" x2="16" y2="15" strokeWidth="2.5" />
          </svg>
          {unread > 0 && (
            <span style={{
              position: 'absolute', top: 2, right: 2,
              background: 'var(--risk-critical)', color: '#fff',
              borderRadius: '50%', width: 18, height: 18,
              fontSize: 10, fontWeight: 700,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              border: '2px solid #fff',
            }}>{unread}</span>
          )}
        </button>
      )}

      {/* ── Chat Window ───────────────────────────────────────────────────── */}
      {open && (
        <div style={{
          position: 'fixed', bottom: 24, right: 24, zIndex: 9999,
          width: 400,
          height: minimised ? 52 : 580,
          borderRadius: 16,
          boxShadow: '0 8px 40px rgba(13,37,87,0.22)',
          display: 'flex', flexDirection: 'column',
          overflow: 'hidden',
          animation: 'paimana-pop-in 0.22s ease',
          background: '#fff',
          border: '1px solid rgba(13,37,87,0.12)',
          transition: 'height 0.25s ease',
        }}>

          {/* Header */}
          <div style={{
            background: 'var(--brand-navy)',
            padding: '0 16px',
            height: 52, minHeight: 52,
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            flexShrink: 0,
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              {/* Avatar */}
              <div style={{
                width: 32, height: 32, borderRadius: '50%',
                background: 'rgba(255,255,255,0.15)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
              }}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="3" y="11" width="18" height="10" rx="2" />
                  <circle cx="12" cy="5" r="2" />
                  <line x1="12" y1="7" x2="12" y2="11" />
                  <line x1="8" y1="15" x2="8" y2="15" strokeWidth="2.5" />
                  <line x1="12" y1="15" x2="12" y2="15" strokeWidth="2.5" />
                  <line x1="16" y1="15" x2="16" y2="15" strokeWidth="2.5" />
                </svg>
              </div>
              <div>
                <div style={{ fontSize: 13, fontWeight: 700, color: '#fff' }}>PAIMANA Assistant</div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#4caf50' }} />
                  <span style={{ fontSize: 10, color: 'rgba(255,255,255,0.7)' }}>
                    {streaming ? 'Thinking…' : 'Online · Groq · llama-3.3-70b'}
                  </span>
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6 }}>
              <HeaderBtn title="Clear chat" onClick={clearChat}>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <polyline points="1 4 1 10 7 10" /><polyline points="23 20 23 14 17 14" />
                  <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15" />
                </svg>
              </HeaderBtn>
              <HeaderBtn title={minimised ? 'Expand' : 'Minimise'} onClick={() => setMinimised(m => !m)}>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
                  {minimised
                    ? <polyline points="18 15 12 9 6 15" />
                    : <polyline points="6 9 12 15 18 9" />}
                </svg>
              </HeaderBtn>
              <HeaderBtn title="Close" onClick={() => setOpen(false)}>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
                  <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </HeaderBtn>
            </div>
          </div>

          {!minimised && (
            <>
              {/* Disclaimer bar */}
              <div style={{
                background: '#fffbe6', borderBottom: '1px solid #ffe58f',
                padding: '5px 14px', fontSize: 10, color: '#7a5c00', flexShrink: 0,
              }}>
                AI may make mistakes. Verify critical decisions against source data.
              </div>

              {/* Messages area */}
              <div style={{
                flex: 1, overflowY: 'auto', padding: '14px 14px 6px',
                display: 'flex', flexDirection: 'column', gap: 10,
              }}>
                {messages.map((msg, i) => (
                  <div key={i} style={{
                    display: 'flex',
                    flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                    gap: 8, alignItems: 'flex-end',
                  }}>
                    {/* Avatar */}
                    {msg.role === 'assistant' && (
                      <div style={{
                        width: 26, height: 26, borderRadius: '50%',
                        background: 'var(--brand-navy)', flexShrink: 0,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                      }}>
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <rect x="3" y="11" width="18" height="10" rx="2" />
                          <circle cx="12" cy="5" r="2" />
                          <line x1="12" y1="7" x2="12" y2="11" />
                          <line x1="8" y1="15" x2="8" y2="15" strokeWidth="2.5" />
                          <line x1="12" y1="15" x2="12" y2="15" strokeWidth="2.5" />
                          <line x1="16" y1="15" x2="16" y2="15" strokeWidth="2.5" />
                        </svg>
                      </div>
                    )}
                    <div style={{
                      maxWidth: '82%',
                      padding: '9px 12px',
                      borderRadius: msg.role === 'user' ? '14px 14px 4px 14px' : '14px 14px 14px 4px',
                      background: msg.role === 'user' ? 'var(--brand-navy)' : '#f4f6fb',
                      color: msg.role === 'user' ? '#fff' : 'var(--text-body)',
                    }}>
                      {msg.role === 'user'
                        ? <span style={{ fontSize: 12.5 }}>{msg.content}</span>
                        : msg.content === '' && msg._streaming
                          ? <TypingDots />
                          : <MsgContent text={msg.content} />
                      }
                      {msg._streaming && msg.content !== '' && (
                        <span style={{
                          display: 'inline-block', width: 7, height: 12,
                          background: 'var(--brand-navy)', marginLeft: 2,
                          animation: 'paimana-dot-bounce 0.8s infinite', verticalAlign: 'text-bottom',
                          borderRadius: 2,
                        }} />
                      )}
                    </div>
                  </div>
                ))}
                <div ref={bottomRef} />
              </div>

              {/* Suggestions */}
              {messages.length <= 2 && (
                <div style={{ padding: '4px 14px 6px', flexShrink: 0 }}>
                  <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 6, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                    Try asking
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                    {suggestions.map((s, i) => (
                      <button
                        key={i}
                        className="paimana-suggestion"
                        onClick={() => sendMessage(s)}
                        disabled={streaming}
                        style={{
                          textAlign: 'left', background: '#f0f4ff',
                          border: '1px solid rgba(13,37,87,0.12)',
                          borderRadius: 8, padding: '6px 10px',
                          fontSize: 11.5, color: 'var(--brand-navy)',
                          cursor: 'pointer', transition: 'background 0.15s',
                        }}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Input area */}
              <div style={{
                padding: '10px 12px', borderTop: '1px solid var(--border-light)',
                display: 'flex', gap: 8, alignItems: 'flex-end', flexShrink: 0,
              }}>
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask about projects, risks, costs…"
                  disabled={streaming}
                  rows={1}
                  style={{
                    flex: 1, border: '1px solid var(--border-light)',
                    borderRadius: 10, padding: '8px 12px',
                    fontSize: 12.5, fontFamily: 'var(--font-sans)',
                    resize: 'none', outline: 'none',
                    background: streaming ? '#f8f8f8' : '#fff',
                    color: 'var(--text-body)',
                    lineHeight: 1.5,
                    maxHeight: 90, overflowY: 'auto',
                  }}
                />
                <button
                  className="paimana-send-btn"
                  onClick={() => sendMessage()}
                  disabled={!input.trim() || streaming}
                  style={{
                    width: 36, height: 36, borderRadius: '50%',
                    background: (!input.trim() || streaming) ? '#c5cfe0' : 'var(--brand-navy)',
                    border: 'none', cursor: (!input.trim() || streaming) ? 'default' : 'pointer',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    flexShrink: 0, transition: 'background 0.15s',
                  }}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                    <line x1="22" y1="2" x2="11" y2="13" />
                    <polygon points="22 2 15 22 11 13 2 9 22 2" />
                  </svg>
                </button>
              </div>

              {/* Footer */}
              <div style={{
                padding: '4px 14px 8px', textAlign: 'center',
                fontSize: 9.5, color: 'var(--text-disabled)', flexShrink: 0,
              }}>
                PAIMANA-AI · MoSPI · Powered by Groq (llama-3.3-70b) · 14,400 req/day free
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
}

// Small icon button for the header
function HeaderBtn({ onClick, title, children }) {
  return (
    <button
      onClick={onClick}
      title={title}
      style={{
        width: 28, height: 28, borderRadius: 7,
        background: 'rgba(255,255,255,0.12)', border: 'none',
        cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center',
        color: 'rgba(255,255,255,0.85)', transition: 'background 0.15s',
      }}
      onMouseEnter={e => e.currentTarget.style.background = 'rgba(255,255,255,0.22)'}
      onMouseLeave={e => e.currentTarget.style.background = 'rgba(255,255,255,0.12)'}
    >
      {children}
    </button>
  );
}
