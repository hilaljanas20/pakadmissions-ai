const BASE = 'http://localhost:8000';

const req = async (path, opts = {}) => {
  const res = await fetch(`${BASE}${path}`, opts);
  if (!res.ok) {
    const err = await res.text().catch(() => `HTTP ${res.status}`);
    throw new Error(err || `HTTP ${res.status}`);
  }
  return res.json();
};

export const getHealth = () => req('/health');
export const getStats  = () => req('/stats');

export const queryRAG = (question) =>
  req('/query', {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ question }),
  });

export const uploadDocument = (file) => {
  const form = new FormData();
  form.append('file', file);
  return req('/upload-docs', { method: 'POST', body: form });
};

export const reindexData = () =>
  req('/index-data', { method: 'POST' });