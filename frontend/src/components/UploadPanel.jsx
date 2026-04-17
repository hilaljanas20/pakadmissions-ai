import { useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { uploadDocument, reindexData } from '../api/client';

const FileIcon = ({ ext }) => {
  const colors = {
    PDF:  { fg: '#f87171', bg: 'rgba(248,113,113,0.15)' },
    TXT:  { fg: '#a5b4fc', bg: 'rgba(165,180,252,0.15)' },
    JSON: { fg: '#34d399', bg: 'rgba(52,211,153,0.15)' },
  };
  const c = colors[ext] || { fg: '#94a3b8', bg: 'rgba(148,163,184,0.12)' };
  return (
    <div style={{
      width: 32, height: 32, borderRadius: 8, flexShrink: 0,
      background: c.bg, display: 'flex', alignItems: 'center',
      justifyContent: 'center', fontSize: 9, fontWeight: 800,
      color: c.fg, letterSpacing: '0.03em',
    }}>{ext}</div>
  );
};

const StatusPill = ({ type, text }) => {
  const styles = {
    ok:      { bg: 'rgba(16,185,129,0.12)', border: 'rgba(52,211,153,0.25)', color: '#34d399' },
    err:     { bg: 'rgba(239,68,68,0.12)',  border: 'rgba(248,113,113,0.25)', color: '#f87171' },
    loading: { bg: 'rgba(99,102,241,0.12)', border: 'rgba(165,180,252,0.25)', color: '#a5b4fc' },
  };
  const s = styles[type] || styles.loading;
  return (
    <motion.div
      initial={{ opacity: 0, y: -4, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -4 }}
      transition={{ duration: 0.2 }}
      style={{
        padding: '8px 12px', borderRadius: 10, fontSize: 12,
        background: s.bg, border: `1px solid ${s.border}`, color: s.color,
        display: 'flex', alignItems: 'center', gap: 7,
      }}
    >
      {type === 'loading' && (
        <div style={{
          width: 12, height: 12, borderRadius: '50%', flexShrink: 0,
          border: '1.5px solid rgba(165,180,252,0.3)',
          borderTopColor: '#a5b4fc',
          animation: 'spin 0.7s linear infinite',
        }} />
      )}
      {type === 'ok'  && <span style={{ fontSize: 13 }}>✓</span>}
      {type === 'err' && <span style={{ fontSize: 13 }}>✕</span>}
      <span>{text}</span>
    </motion.div>
  );
};

export default function UploadPanel({ onUploadSuccess }) {
  const [dragging, setDragging]     = useState(false);
  const [status, setStatus]         = useState(null);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [reindexing, setReindexing] = useState(false);
  const inputRef                    = useRef();

  const handleFile = async (file) => {
    if (!file) return;

    const ext = file.name.split('.').pop().toLowerCase();
    const allowed = ['pdf', 'txt', 'json'];
    if (!allowed.includes(ext)) {
      setStatus({ type: 'err', text: `"${ext}" not supported. Use .pdf, .txt, or .json` });
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setStatus({ type: 'err', text: 'File too large. Max 20 MB.' });
      return;
    }

    setStatus({ type: 'loading', text: `Uploading ${file.name}…` });

    try {
      const result = await uploadDocument(file);
      setStatus({ type: 'ok', text: `${result.chunks_added} chunks indexed · Total: ${result.total_chunks}` });
      setUploadedFiles(prev => {
        if (prev.find(f => f.name === file.name)) return prev;
        return [...prev, {
          name: file.name,
          ext:  ext.toUpperCase(),
          chunks: result.chunks_added,
          size: (file.size / 1024).toFixed(1) + ' KB',
        }];
      });
      onUploadSuccess?.(result);
    } catch (e) {
      setStatus({ type: 'err', text: 'Upload failed — is the backend running on port 8000?' });
    }
  };

  const handleReindex = async () => {
    setReindexing(true);
    setStatus({ type: 'loading', text: 'Re-indexing data/ folder in background…' });
    try {
      await reindexData();
      setStatus({ type: 'ok', text: 'Re-index started. Check /stats for progress.' });
    } catch {
      setStatus({ type: 'err', text: 'Re-index failed — check backend logs.' });
    } finally {
      setReindexing(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>

      {/* ── Drop Zone ── */}
      <motion.div
        animate={{
          borderColor: dragging
            ? 'rgba(99,102,241,0.7)'
            : 'rgba(255,255,255,0.09)',
          background: dragging
            ? 'rgba(99,102,241,0.08)'
            : 'rgba(255,255,255,0.02)',
          scale: dragging ? 1.01 : 1,
        }}
        transition={{ duration: 0.18 }}
        onDragOver={e => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        style={{
          border: '1.5px dashed rgba(255,255,255,0.09)',
          borderRadius: 14,
          padding: '28px 16px',
          textAlign: 'center',
          cursor: 'pointer',
          userSelect: 'none',
        }}
      >
        <motion.div
          animate={{ y: dragging ? -4 : 0 }}
          transition={{ duration: 0.2 }}
          style={{ fontSize: 28, marginBottom: 10, lineHeight: 1 }}
        >
          {dragging ? '📥' : '📂'}
        </motion.div>

        <p style={{ fontSize: 13, fontWeight: 500, color: 'rgba(255,255,255,0.55)', marginBottom: 4 }}>
          {dragging ? 'Drop to upload' : 'Drop file here or click to browse'}
        </p>
        <p style={{ fontSize: 11, color: 'rgba(255,255,255,0.22)' }}>
          .pdf &nbsp;·&nbsp; .txt &nbsp;·&nbsp; .json &nbsp;·&nbsp; max 20 MB
        </p>

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.txt,.json"
          style={{ display: 'none' }}
          onChange={e => {
            if (e.target.files[0]) handleFile(e.target.files[0]);
            e.target.value = '';
          }}
        />
      </motion.div>

      {/* ── Status Message ── */}
      <AnimatePresence>
        {status && <StatusPill key={status.text} type={status.type} text={status.text} />}
      </AnimatePresence>

      {/* ── Uploaded This Session ── */}
      <AnimatePresence>
        {uploadedFiles.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >
            <p style={{ fontSize: 10, fontWeight: 700, letterSpacing: '0.07em', textTransform: 'uppercase', color: 'rgba(255,255,255,0.22)', marginBottom: 7 }}>
              Uploaded this session
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
              {uploadedFiles.map((f, i) => (
                <motion.div
                  key={f.name}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  style={{
                    display: 'flex', alignItems: 'center', gap: 9,
                    padding: '8px 10px', borderRadius: 10,
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.06)',
                  }}
                >
                  <FileIcon ext={f.ext} />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 11.5, fontWeight: 500, color: 'rgba(255,255,255,0.65)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {f.name}
                    </div>
                    <div style={{ fontSize: 10, color: 'rgba(255,255,255,0.25)', marginTop: 1 }}>
                      {f.chunks} chunks · {f.size}
                    </div>
                  </div>
                  <div style={{ width: 7, height: 7, borderRadius: '50%', background: '#10b981', flexShrink: 0 }} />
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Divider ── */}
      <div style={{ height: 1, background: 'rgba(255,255,255,0.05)', margin: '2px 0' }} />

      {/* ── Re-index Button ── */}
      <div>
        <p style={{ fontSize: 11, color: 'rgba(255,255,255,0.3)', marginBottom: 8, lineHeight: 1.5 }}>
          Or re-index all files already in the <code style={{ fontSize: 10, background: 'rgba(255,255,255,0.07)', padding: '1px 5px', borderRadius: 4, color: '#a5b4fc' }}>data/</code> folder:
        </p>
        <motion.button
          whileHover={{ background: 'rgba(99,102,241,0.15)' }}
          whileTap={{ scale: 0.97 }}
          onClick={handleReindex}
          disabled={reindexing}
          style={{
            width: '100%',
            padding: '9px 14px',
            borderRadius: 10,
            fontSize: 12, fontWeight: 500,
            background: 'rgba(99,102,241,0.08)',
            border: '1px solid rgba(99,102,241,0.2)',
            color: reindexing ? 'rgba(165,180,252,0.4)' : '#a5b4fc',
            cursor: reindexing ? 'not-allowed' : 'pointer',
            fontFamily: 'inherit',
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 7,
            transition: 'background 0.18s, color 0.18s',
          }}
        >
          {reindexing && (
            <div style={{
              width: 11, height: 11, borderRadius: '50%',
              border: '1.5px solid rgba(165,180,252,0.3)',
              borderTopColor: '#a5b4fc',
              animation: 'spin 0.7s linear infinite',
            }} />
          )}
          {reindexing ? 'Re-indexing…' : '↻ Re-index data/ folder'}
        </motion.button>
      </div>
    </div>
  );
}