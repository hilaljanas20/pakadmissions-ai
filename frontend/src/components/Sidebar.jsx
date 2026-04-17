import { useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { uploadDocument } from '../api/client';

const SAMPLE_QS = [
  'What is the merit formula for NUST CS?',
  'Can I get scholarship with 75% FSc marks?',
  'What are FAST entry test requirements?',
  'How is UET aggregate calculated?',
  'Documents needed for Ehsaas scholarship?',
  'GIKI engineering seat distribution?',
  'Minimum CGPA for Fulbright scholarship?',
  'I have A-Levels, how do I apply?',
];

const KB_FILES = [
  { name: 'university_admissions.txt', ext: 'TXT', color: '#6366f1', bg: 'rgba(99,102,241,0.15)' },
  { name: 'scholarships.json',         ext: 'JSON', color: '#10b981', bg: 'rgba(16,185,129,0.15)' },
  { name: 'hec_guidelines.txt',        ext: 'TXT',  color: '#f59e0b', bg: 'rgba(245,158,11,0.15)' },
];

const TabBtn = ({ active, onClick, children }) => (
  <button onClick={onClick} style={{
    flex: 1, padding: '6px 0',
    borderRadius: 8, fontSize: 12, fontWeight: 500,
    fontFamily: 'inherit', cursor: 'pointer',
    background: active ? 'rgba(99,102,241,0.2)' : 'transparent',
    color: active ? '#a5b4fc' : 'rgba(255,255,255,0.35)',
    border: active ? '1px solid rgba(99,102,241,0.3)' : '1px solid transparent',
    transition: 'all 0.18s',
  }}>{children}</button>
);

export default function Sidebar({ onQuestion, status, stats }) {
  const [tab, setTab]                 = useState('ask');
  const [uploading, setUploading]     = useState(false);
  const [uploadMsg, setUploadMsg]     = useState(null);
  const [dragging, setDragging]       = useState(false);
  const [localFiles, setLocalFiles]   = useState([...KB_FILES]);
  const fileRef                       = useRef();

  const handleFile = async (file) => {
    if (!file) return;
    const allowed = ['.pdf', '.txt', '.json'];
    if (!allowed.some(ext => file.name.toLowerCase().endsWith(ext))) {
      setUploadMsg({ type: 'err', text: 'Only .pdf, .txt, .json allowed' });
      return;
    }
    setUploading(true);
    setUploadMsg(null);
    try {
      const res = await uploadDocument(file);
      setUploadMsg({ type: 'ok', text: `✓ ${res.chunks_added} chunks indexed` });
      setLocalFiles(prev => {
        if (prev.find(f => f.name === file.name)) return prev;
        const ext = file.name.split('.').pop().toUpperCase();
        return [...prev, { name: file.name, ext, color: '#6366f1', bg: 'rgba(99,102,241,0.15)' }];
      });
    } catch (e) {
      setUploadMsg({ type: 'err', text: 'Upload failed — is backend running?' });
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault(); setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  return (
    <motion.aside
      initial={{ x: -20, opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      transition={{ duration: 0.4, ease: [0.4,0,0.2,1] }}
      style={{
        width: 'var(--sidebar-w)', flexShrink: 0,
        display: 'flex', flexDirection: 'column',
        borderRight: '1px solid rgba(255,255,255,0.06)',
        background: 'rgba(8,8,20,0.7)',
        backdropFilter: 'blur(24px)',
        overflow: 'hidden',
      }}
    >
      {/* Logo */}
      <div style={{ padding: '20px 16px 16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 14 }}>
          <div style={{
            width: 36, height: 36, borderRadius: 11,
            background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontWeight: 800, fontSize: 16, color: '#fff', flexShrink: 0,
            boxShadow: '0 0 20px rgba(99,102,241,0.4)',
          }}>P</div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 13.5, color: '#f0f0fc' }}>PakAdmissions</div>
            <div style={{ fontSize: 10.5, color: 'rgba(255,255,255,0.3)', marginTop: 1 }}>AI Assistant</div>
          </div>
        </div>

        {/* Status */}
        <div style={{
          display: 'flex', alignItems: 'center', gap: 7,
          padding: '7px 11px', borderRadius: 10,
          background: 'rgba(255,255,255,0.03)',
          border: '1px solid rgba(255,255,255,0.06)',
        }}>
          <motion.div
            animate={{ opacity: [1, 0.4, 1] }}
            transition={{ duration: 2, repeat: Infinity }}
            style={{
              width: 7, height: 7, borderRadius: '50%', flexShrink: 0,
              background: status === 'online' ? '#10b981' : status === 'offline' ? '#ef4444' : '#f59e0b',
              boxShadow: status === 'online' ? '0 0 6px #10b981' : 'none',
            }}
          />
          <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.4)' }}>
            {status === 'online'
              ? `Online · ${stats?.total_chunks ?? '?'} chunks`
              : status === 'offline' ? 'Backend offline'
              : 'Connecting…'}
          </span>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: 4, padding: '0 12px 12px' }}>
        <TabBtn active={tab === 'ask'}    onClick={() => setTab('ask')}>Ask</TabBtn>
        <TabBtn active={tab === 'files'}  onClick={() => setTab('files')}>Files</TabBtn>
        <TabBtn active={tab === 'upload'} onClick={() => setTab('upload')}>Upload</TabBtn>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', padding: '0 10px' }}>
        <AnimatePresence mode="wait">
          {/* ── Ask tab ── */}
          {tab === 'ask' && (
            <motion.div key="ask"
              initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 8 }} transition={{ duration: 0.2 }}
            >
              <p style={{ fontSize: 9.5, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase', color: 'rgba(255,255,255,0.2)', padding: '2px 4px', marginBottom: 6 }}>
                Sample questions
              </p>
              {SAMPLE_QS.map((q, i) => (
                <motion.button
                  key={i}
                  whileHover={{ x: 3, background: 'rgba(99,102,241,0.1)' }}
                  onClick={() => onQuestion(q)}
                  style={{
                    width: '100%', textAlign: 'left',
                    padding: '8px 10px', borderRadius: 9,
                    fontSize: 12, color: 'rgba(255,255,255,0.5)',
                    lineHeight: 1.45, marginBottom: 2,
                    background: 'transparent',
                    border: '1px solid transparent',
                    cursor: 'pointer', fontFamily: 'inherit',
                    transition: 'background 0.15s, color 0.15s',
                  }}
                  onMouseEnter={e => e.currentTarget.style.color = 'rgba(255,255,255,0.8)'}
                  onMouseLeave={e => e.currentTarget.style.color = 'rgba(255,255,255,0.5)'}
                >
                  {q}
                </motion.button>
              ))}
            </motion.div>
          )}

          {/* ── Files tab ── */}
          {tab === 'files' && (
            <motion.div key="files"
              initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 8 }} transition={{ duration: 0.2 }}
            >
              <p style={{ fontSize: 9.5, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase', color: 'rgba(255,255,255,0.2)', padding: '2px 4px', marginBottom: 8 }}>
                Knowledge base
              </p>
              {localFiles.map((f, i) => (
                <motion.div
                  key={f.name}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  style={{
                    display: 'flex', alignItems: 'center', gap: 8,
                    padding: '8px 10px', borderRadius: 10, marginBottom: 4,
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.05)',
                  }}
                >
                  <div style={{
                    width: 28, height: 28, borderRadius: 7,
                    background: f.bg, flexShrink: 0,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: 8.5, fontWeight: 800, color: f.color, letterSpacing: '0.02em',
                  }}>{f.ext}</div>
                  <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.45)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {f.name}
                  </span>
                </motion.div>
              ))}
            </motion.div>
          )}

          {/* ── Upload tab ── */}
          {tab === 'upload' && (
            <motion.div key="upload"
              initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 8 }} transition={{ duration: 0.2 }}
            >
              <p style={{ fontSize: 9.5, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase', color: 'rgba(255,255,255,0.2)', padding: '2px 4px', marginBottom: 10 }}>
                Add to knowledge base
              </p>

              <div
                onDragOver={e => { e.preventDefault(); setDragging(true); }}
                onDragLeave={() => setDragging(false)}
                onDrop={onDrop}
                onClick={() => fileRef.current?.click()}
                style={{
                  borderRadius: 12,
                  border: `1.5px dashed ${dragging ? 'rgba(99,102,241,0.6)' : 'rgba(255,255,255,0.1)'}`,
                  padding: '28px 16px',
                  textAlign: 'center', cursor: 'pointer',
                  background: dragging ? 'rgba(99,102,241,0.07)' : 'rgba(255,255,255,0.02)',
                  transition: 'all 0.2s',
                  marginBottom: 8,
                }}
              >
                <div style={{ fontSize: 22, marginBottom: 8 }}>
                  {uploading ? '⏳' : '📂'}
                </div>
                <p style={{ fontSize: 12, color: 'rgba(255,255,255,0.45)', lineHeight: 1.5 }}>
                  {uploading ? 'Processing…' : 'Drop file here or click to browse'}
                </p>
                <p style={{ fontSize: 10.5, color: 'rgba(255,255,255,0.2)', marginTop: 4 }}>
                  .pdf · .txt · .json
                </p>
              </div>

              <input
                ref={fileRef} type="file" accept=".pdf,.txt,.json"
                style={{ display: 'none' }}
                onChange={e => { if (e.target.files[0]) handleFile(e.target.files[0]); e.target.value = ''; }}
              />

              <AnimatePresence>
                {uploadMsg && (
                  <motion.div
                    initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }} transition={{ duration: 0.2 }}
                    style={{
                      padding: '8px 11px', borderRadius: 9, fontSize: 11.5,
                      background: uploadMsg.type === 'ok' ? 'rgba(16,185,129,0.12)' : 'rgba(239,68,68,0.12)',
                      color: uploadMsg.type === 'ok' ? '#34d399' : '#f87171',
                      border: `1px solid ${uploadMsg.type === 'ok' ? 'rgba(52,211,153,0.2)' : 'rgba(248,113,113,0.2)'}`,
                    }}
                  >{uploadMsg.text}</motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Footer */}
      <div style={{ padding: '12px 16px', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
        <p style={{ fontSize: 10, color: 'rgba(255,255,255,0.15)', lineHeight: 1.5 }}>
          FastAPI · FAISS · sentence-transformers · HF Inference
        </p>
      </div>
    </motion.aside>
  );
}