import { motion } from 'framer-motion';
import CitationCard from './CitationCard';

function TypingDots() {
  return (
    <div style={{ display: 'flex', gap: 5, alignItems: 'center', padding: '2px 0' }}>
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          animate={{ y: [0, -5, 0] }}
          transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.15, ease: 'easeInOut' }}
          style={{
            width: 6, height: 6,
            borderRadius: '50%',
            background: 'rgba(99,102,241,0.7)',
          }}
        />
      ))}
    </div>
  );
}

const AIAvatar = () => (
  <div style={{
    width: 30, height: 30, borderRadius: 10, flexShrink: 0,
    background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontSize: 12, fontWeight: 800, color: '#fff',
    boxShadow: '0 0 16px rgba(99,102,241,0.4)',
  }}>P</div>
);

const UserAvatar = () => (
  <div style={{
    width: 30, height: 30, borderRadius: 10, flexShrink: 0,
    background: 'rgba(255,255,255,0.08)',
    border: '1px solid rgba(255,255,255,0.12)',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.6)',
  }}>U</div>
);

export default function MessageBubble({ msg, isLast }) {
  const isUser = msg.role === 'user';

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
      style={{
        display: 'flex',
        flexDirection: isUser ? 'row-reverse' : 'row',
        alignItems: 'flex-start',
        gap: 10,
        marginBottom: 6,
      }}
    >
      {isUser ? <UserAvatar /> : <AIAvatar />}

      <div style={{ maxWidth: '76%', minWidth: 48 }}>
        <div style={{
          padding: '11px 15px',
          borderRadius: isUser
            ? '18px 4px 18px 18px'
            : '4px 18px 18px 18px',
          fontSize: 13.5,
          lineHeight: 1.7,
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word',
          ...(isUser ? {
            background: 'linear-gradient(135deg, #5a5cf0, #7c55e8)',
            color: '#fff',
            boxShadow: '0 4px 20px rgba(99,102,241,0.25)',
          } : {
            background: 'rgba(255,255,255,0.04)',
            border: '1px solid rgba(255,255,255,0.07)',
            color: '#e2e8f0',
            backdropFilter: 'blur(12px)',
          }),
        }}>
          {msg.typing ? <TypingDots /> : msg.content}
        </div>

        {msg.citations && msg.citations.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15, duration: 0.25 }}
            style={{ marginTop: 8 }}
          >
            <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.25)', marginBottom: 5, letterSpacing: '0.04em', textTransform: 'uppercase', fontWeight: 600 }}>
              {msg.citations.length} source{msg.citations.length > 1 ? 's' : ''}
            </p>
            {msg.citations.map((c, i) => (
              <CitationCard key={c.number} citation={c} index={i} />
            ))}
          </motion.div>
        )}

        {msg.error && (
          <p style={{ marginTop: 6, fontSize: 11, color: '#ef4444', padding: '5px 10px', background: 'rgba(239,68,68,0.08)', borderRadius: 8 }}>
            {msg.error}
          </p>
        )}
      </div>
    </motion.div>
  );
}