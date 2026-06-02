'use client';

import { useState } from 'react';
import { Card } from '@/components/ui';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

interface ParsedItem {
  id?: string;
  input: string;
  output: string;
  reference?: string;
  metadata?: Record<string, unknown>;
}

interface ParseResult {
  items: ParsedItem[];
  row_count: number;
  columns: string[];
  format: string;
}

export function DatasetUploader({ projectId }: { projectId: string }) {
  const [file, setFile] = useState<File | null>(null);
  const [parsed, setParsed] = useState<ParseResult | null>(null);
  const [name, setName] = useState('');
  const [status, setStatus] = useState<'idle' | 'parsing' | 'saving' | 'done' | 'error'>('idle');
  const [error, setError] = useState('');

  async function handleParse() {
    if (!file) return;
    setStatus('parsing');
    setError('');
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await fetch(`${API_BASE}/api/datasets/parse`, { method: 'POST', body: form });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json() as ParseResult;
      setParsed(data);
      if (!name) setName(file.name.replace(/\.[^.]+$/, ''));
    } catch (e) {
      setError(String(e));
      setStatus('error');
      return;
    }
    setStatus('idle');
  }

  async function handleSave() {
    if (!parsed) return;
    setStatus('saving');
    setError('');
    try {
      const res = await fetch(`${API_BASE}/api/datasets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: projectId,
          name,
          source_format: parsed.format,
          schema_mapping: { input: 'input', output: 'output', reference: 'reference', metadata: 'metadata' },
          items: parsed.items,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      setStatus('done');
    } catch (e) {
      setError(String(e));
      setStatus('error');
    }
  }

  return (
    <Card>
      <h2 className="text-xl font-semibold">Upload dataset</h2>
      <p className="mt-1 text-sm text-slate-400">CSV, JSONL, or Parquet. Required columns: input, output. Optional: reference, metadata, trace.</p>

      <div className="mt-4 space-y-4">
        <input
          type="file"
          accept=".csv,.jsonl,.parquet"
          className="block w-full text-sm text-slate-300 file:mr-4 file:rounded-md file:border-0 file:bg-sky-500/10 file:px-4 file:py-2 file:text-sky-300"
          onChange={(e) => { setFile(e.target.files?.[0] ?? null); setParsed(null); setStatus('idle'); }}
        />

        {file && !parsed && (
          <button
            className="rounded-md bg-sky-500 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-60"
            disabled={status === 'parsing'}
            onClick={() => void handleParse()}
          >
            {status === 'parsing' ? 'Parsing…' : 'Parse file'}
          </button>
        )}

        {parsed && (
          <div className="space-y-4">
            <div className="rounded-lg border border-emerald-700/40 bg-emerald-500/5 p-4 text-sm text-emerald-300">
              Parsed {parsed.row_count} rows · columns: {parsed.columns.join(', ')}
            </div>
            <div className="overflow-hidden rounded-lg border border-slate-800">
              <table className="min-w-full divide-y divide-slate-800 text-xs">
                <thead className="bg-slate-950/80 text-slate-400">
                  <tr>
                    <th className="px-3 py-2 text-left">Input</th>
                    <th className="px-3 py-2 text-left">Output</th>
                    <th className="px-3 py-2 text-left">Reference</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {parsed.items.slice(0, 5).map((item, i) => (
                    <tr key={i}>
                      <td className="max-w-xs truncate px-3 py-2 text-slate-300">{item.input}</td>
                      <td className="max-w-xs truncate px-3 py-2 text-slate-300">{item.output}</td>
                      <td className="max-w-xs truncate px-3 py-2 text-slate-400">{item.reference ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center gap-3">
              <input
                className="flex-1 rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                placeholder="Dataset name"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
              <button
                className="rounded-md bg-sky-500 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-60"
                disabled={status === 'saving' || !name}
                onClick={() => void handleSave()}
              >
                {status === 'saving' ? 'Saving…' : 'Save dataset'}
              </button>
            </div>
          </div>
        )}

        {status === 'done' && (
          <p className="text-sm text-emerald-300">Dataset saved successfully.</p>
        )}
        {error && <p className="text-sm text-red-400">{error}</p>}
      </div>
    </Card>
  );
}
