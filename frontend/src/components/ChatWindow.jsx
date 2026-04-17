import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import MessageBubble from './MessageBubble';

const EmptyState = () => (
  <motion.div
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.5 }}
    style={{
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '40px 24px',
      textAlign: 'center',
    }}
  >
    <motion.div
      animate={{ y: [0, -8, 0] }}
      transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
      style={{
        width: 64, height: 64, borderRadius: 20,
        background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: 28, fontWeight: 800, color: '#fff',
        boxShadow: '0 0 40px rgba(99,102,241,0.4)',
        marginBottom: 20,
      }}
    >P</motion.div>

    <h2 style={{ fontSize: 22, fontWeight: 700, color: '#f0f0fc', marginBottom: 8 }}>
      PakAdmissions AI
    </h2>
    <p style={{ fontSize: 13.5, color: 'rgba(255,255,255,0.38)', maxWidth: 340, lineHeight: 1.7, marginBottom: 28 }}>
      Your intelligent guide for Pakistani university admissions, merit formulas, scholarships, and HEC guidelines.
    </p>

    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, width: '100%', maxWidth: 480 }}>
      {[
        { icon: '🎓', text: 'Merit formulas for NUST, FAST, UET' },
        { icon: '💰', text: 'Scholarship eligibility & amounts' },
        { icon: '📋', text: 'HEC guidelines & requirements' },
        { icon: '📄', text: 'Entry test requirements & dates' },
      ].map((item, i) => (
        <motion.div
          key={i}
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.1 + i * 0.06, duration: 0.3 }}
          style={{
            padding: '12px 14px',
            borderRadius: 12,
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.06)',
            display: 'flex', alignItems: 'flex-start', gap: 8,
          }}
        >
          <span style={{ fontSize: 16 }}>{item.icon}</span>
          <span style={{ fontSize: 12, color: 'rgba(255,255,255,0.4)', lineHeight: 1.5 }}>{item.text}</span>
        </motion.div>
      ))}
    </div>
  </motion.div>
);

export default function ChatWindow({ messages }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const hasMessages = messages.length > 0;

  return (
    <div style={{
      flex: 1,
      overflowY: 'auto',
      padding: '20px 20px 8px',
      display: 'flex',
      flexDirection: 'column',
    }}>
      {!hasMessages ? (
        <EmptyState />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {messages.map((msg, i) => (
            <MessageBubble key={msg.id} msg={msg} isLast={i === messages.length - 1} />
          ))}
        </div>
      )}
      <div ref={bottomRef} style={{ height: 4 }} />
    </div>
  );
}