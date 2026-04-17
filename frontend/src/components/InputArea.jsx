import { useRef, useState } from 'react';
import { motion } from 'framer-motion';

const SendIcon = ({ loading }) =>
  loading ? (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <circle cx="8" cy="8" r="6" stroke="rgba(255,255,255,0.3)" strokeWidth="1.5"/>
      <path d="M8 2a6 6 0 0 1 6 6" stroke="#fff" strokeWidth="1.5" strokeLinecap="round"
        style={{ transformOrigin:'8px 8px', animation:'spin 0.8s linear infinite' }}/>
    </svg>
  ) : (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <path d="M2 8L14 2L8 14L7 9L2 8Z" stroke="currentColor" strokeWidth="1.5"
        strokeLinejoin="round" strokeLinecap="round" fill="none"/>
    </svg>
  );

export default function InputArea({ onSend, loading }) {
  const [value, setValue]     = useState('');
  const [focused, setFocused] = useState(false);
  const textareaRef           = useRef(null);

  const handleInput = (e) => {
    setValue(e.target.value);
    const ta = textareaRef.current;
    if (ta) {
      ta.style.height = 'auto';
      ta.style.height = Math.min(ta.scrollHeight, 140) + 'px';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  const submit = () => {
    const q = value.trim();
    if (!q || loading) return;
    onSend(q);
    setValue('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  };

  const canSend = value.trim().length > 0 && !loading;

  return (
    <div style={{ padding: '10px 20px 16px' }}>
      <motion.div
        animate={{
          borderColor: focused
            ? 'rgba(99,102,241,0.5)'
            : 'rgba(255,255,255,0.07)',
          boxShadow: focused
            ? '0 0 0 3px rgba(99,102,241,0.1)'
            : '0 0 0 0px transparent',
        }}
        transition={{ duration: 0.2 }}
        style={{
          display: 'flex',
          alignItems: 'flex-end',
          gap: 10,
          padding: '10px 12px 10px 16px',
          borderRadius: 16,
          background: 'rgba(255,255,255,0.04)',
          border: '1px solid rgba(255,255,255,0.07)',
          backdropFilter: 'blur(12px)',
        }}
      >
        <textarea
          ref={textareaRef}
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          placeholder="Ask about admissions, scholarships, merit formulas…"
          rows={1}
          disabled={loading}
          style={{
            flex: 1,
            background: 'none',
            border: 'none',
            outline: 'none',
            resize: 'none',
            fontSize: 13.5,
            lineHeight: 1.6,
            color: '#f0f0fc',
            minHeight: 24,
            maxHeight: 140,
            overflowY: 'auto',
            caretColor: '#6366f1',
          }}
        />

        <motion.button
          whileHover={canSend ? { scale: 1.05 } : {}}
          whileTap={canSend ? { scale: 0.95 } : {}}
          onClick={submit}
          disabled={!canSend}
          style={{
            flexShrink: 0,
            width: 34, height: 34,
            borderRadius: 10,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: canSend
              ? 'linear-gradient(135deg, #6366f1, #8b5cf6)'
              : 'rgba(255,255,255,0.06)',
            color: canSend ? '#fff' : 'rgba(255,255,255,0.25)',
            boxShadow: canSend ? '0 4px 16px rgba(99,102,241,0.35)' : 'none',
            transition: 'background 0.2s, box-shadow 0.2s, color 0.2s',
            cursor: canSend ? 'pointer' : 'not-allowed',
            border: 'none',
          }}
        >
          <SendIcon loading={loading} />
        </motion.button>
      </motion.div>

      <p style={{ textAlign: 'center', fontSize: 10.5, color: 'rgba(255,255,255,0.18)', marginTop: 8, letterSpacing: '0.02em' }}>
        Enter to send · Shift+Enter for new line · Answers grounded in knowledge base
      </p>
    </div>
  );
}