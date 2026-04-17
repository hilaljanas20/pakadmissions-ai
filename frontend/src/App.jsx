import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import Sidebar from './components/Sidebar';
import ChatWindow from './components/ChatWindow';
import InputArea from './components/InputArea';
import { queryRAG, getHealth, getStats } from './api/client';

let msgId = 0;
const newId = () => ++msgId;

const mkMsg = (role, content, extra = {}) => ({
  id: newId(), role, content, ...extra,
});

export default function App() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading]   = useState(false);
  const [status, setStatus]     = useState('connecting');
  const [stats, setStats]       = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => {
    const check = async () => {
      try {
        await getHealth();
        setStatus('online');
        const s = await getStats().catch(() => null);
        if (s) setStats(s);
      } catch {
        setStatus('offline');
      }
    };
    check();
    const interval = setInterval(check, 30_000);
    return () => clearInterval(interval);
  }, []);

  const send = useCallback(async (question) => {
    if (!question.trim() || loading) return;

    const userMsg   = mkMsg('user', question);
    const typingMsg = mkMsg('assistant', '', { typing: true });

    setMessages(prev => [...prev, userMsg, typingMsg]);
    setLoading(true);

    try {
      const data = await queryRAG(question);
      setMessages(prev =>
        prev
          .filter(m => !m.typing)
          .concat(mkMsg('assistant', data.answer, { citations: data.citations || [] }))
      );
    } catch (e) {
      setMessages(prev =>
        prev
          .filter(m => !m.typing)
          .concat(mkMsg('assistant',
            'Unable to reach the backend. Make sure FastAPI is running on port 8000.',
            { error: e.message }
          ))
      );
    } finally {
      setLoading(false);
    }
  }, [loading]);

  const clearChat = () => setMessages([]);

  return (
    <div style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>

      {/* Sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 'var(--sidebar-w)', opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: [0.4,0,0.2,1] }}
            style={{ overflow: 'hidden', flexShrink: 0 }}
          >
            <Sidebar
              onQuestion={q => { if (!loading) send(q); }}
              status={status}
              stats={stats}
            />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Main panel */}
      <div style={{
        flex: 1, display: 'flex', flexDirection: 'column',
        overflow: 'hidden', minWidth: 0,
      }}>
        {/* Header */}
        <motion.header
          initial={{ y: -20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ duration: 0.35 }}
          style={{
            display: 'flex', alignItems: 'center',
            justifyContent: 'space-between',
            padding: '0 20px',
            height: 56,
            borderBottom: '1px solid rgba(255,255,255,0.06)',
            background: 'rgba(8,8,20,0.5)',
            backdropFilter: 'blur(16px)',
            flexShrink: 0,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              style={{
                width: 32, height: 32, borderRadius: 8,
                background: 'rgba(255,255,255,0.04)',
                border: '1px solid rgba(255,255,255,0.07)',
                display: 'flex', flexDirection: 'column',
                alignItems: 'center', justifyContent: 'center',
                gap: 4, cursor: 'pointer',
              }}
            >
              {[0,1,2].map(i => (
                <div key={i} style={{
                  width: 14, height: 1.5,
                  borderRadius: 1,
                  background: 'rgba(255,255,255,0.4)',
                  transition: 'width 0.2s',
                  width: i === 1 ? 10 : 14,
                }} />
              ))}
            </button>

            <div>
              <span style={{ fontSize: 14, fontWeight: 600, color: '#f0f0fc' }}>
                PakAdmissions AI
              </span>
              <span style={{ fontSize: 11.5, color: 'rgba(255,255,255,0.3)', marginLeft: 8 }}>
                RAG-powered · grounded responses
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            {messages.length > 0 && (
              <motion.button
                whileHover={{ background: 'rgba(255,255,255,0.07)' }}
                whileTap={{ scale: 0.96 }}
                onClick={clearChat}
                style={{
                  padding: '5px 13px',
                  borderRadius: 8,
                  fontSize: 12,
                  color: 'rgba(255,255,255,0.4)',
                  background: 'rgba(255,255,255,0.04)',
                  border: '1px solid rgba(255,255,255,0.07)',
                  cursor: 'pointer', fontFamily: 'inherit',
                  transition: 'background 0.15s',
                }}
              >Clear</motion.button>
            )}

            <div style={{
              display: 'flex', alignItems: 'center', gap: 6,
              padding: '5px 11px', borderRadius: 8,
              background: status === 'online' ? 'rgba(16,185,129,0.1)' : 'rgba(239,68,68,0.1)',
              border: `1px solid ${status === 'online' ? 'rgba(16,185,129,0.2)' : 'rgba(239,68,68,0.2)'}`,
            }}>
              <motion.div
                animate={{ opacity: [1, 0.3, 1] }}
                transition={{ duration: 1.8, repeat: Infinity }}
                style={{
                  width: 6, height: 6, borderRadius: '50%',
                  background: status === 'online' ? '#10b981' : '#ef4444',
                }}
              />
              <span style={{ fontSize: 11, fontWeight: 500, color: status === 'online' ? '#34d399' : '#f87171' }}>
                {status === 'online' ? 'Connected' : 'Offline'}
              </span>
            </div>
          </div>
        </motion.header>

        {/* Chat + Input */}
        <ChatWindow messages={messages} />
        <InputArea onSend={send} loading={loading} />
      </div>
    </div>
  );
}