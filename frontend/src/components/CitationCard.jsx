import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

const scoreColor = (s) => {
  if (s >= 0.85) return { fg: '#10b981', bg: 'rgba(16,185,129,0.12)' };
  if (s >= 0.70) return { fg: '#f59e0b', bg: 'rgba(245,158,11,0.12)' };
  return               { fg: '#94a3b8', bg: 'rgba(148,163,184,0.1)'  };
};

export default function CitationCard({ citation, index }) {
  const [open, setOpen] = useState(false);
  const { fg, bg } = scoreColor(citation.score);
  const pct = Math.round(citation.score * 100);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.06, duration: 0.25 }}
      style={{
        marginBottom: 6,
        borderRadius: 10,
        border: `1px solid ${open ? 'rgba(99,102,241,0.25)' : 'rgba(255,255,255,0.06)'}`,
        overflow: 'hidden',
        background: open ? 'rgba(99,102,241,0.05)' : 'rgba(255,255,255,0.02)',
        transition: 'border-color 0.2s, background 0.2s',
      }}
    >
      <button
        onClick={() => setOpen(!open)}
        style={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '7px 11px',
          background: 'none',
          cursor: 'pointer',
          textAlign: 'left',
        }}
      >
        <span style={{
          flexShrink: 0,
          width: 20, height: 20,
          borderRadius: 6,
          background: 'rgba(99,102,241,0.2)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 10, fontWeight: 700, color: '#6366f1',
        }}>{citation.number}</span>

        <span style={{ flex: 1, fontSize: 11, color: 'rgba(255,255,255,0.55)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {citation.source}
        </span>

        <span style={{
          flexShrink: 0,
          fontSize: 10, fontWeight: 600,
          padding: '2px 7px',
          borderRadius: 99,
          background: bg, color: fg,
        }}>{pct}%</span>

        <motion.span
          animate={{ rotate: open ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          style={{ flexShrink: 0, fontSize: 10, color: 'rgba(255,255,255,0.3)' }}
        >▼</motion.span>
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.22 }}
            style={{ overflow: 'hidden' }}
          >
            <div style={{
              padding: '0 11px 10px',
              fontSize: 12,
              lineHeight: 1.6,
              color: 'rgba(255,255,255,0.4)',
              borderTop: '1px solid rgba(255,255,255,0.05)',
              paddingTop: 8,
              marginTop: 2,
              fontStyle: 'italic',
            }}>
              "{citation.excerpt}"
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}