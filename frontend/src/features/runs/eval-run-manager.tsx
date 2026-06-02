'use client';

import { useState } from 'react';
import { Card } from '@/components/ui';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

interface Dataset {
  id: string;
  name: string;
  version: number;
  itemCount: number;
  sourceFormat: string;
}

interface Rubric {
  id: string;
  name: string;
  version: number;
  taskDescription: string;
}

interface RunResult {
  evaluation_run_id: string;
  name: string;
  status: string;
  sample_item_count: number;
}

export function EvalRunManager({
  projectId,
  datasets,
  rubrics,
}: {
  projectId: string;
  datasets: Dataset[];
  rubrics: Rubric[];
}) {
  const [selectedDataset, setSelectedDataset] = useState('');
  const [selectedRubric, setSelectedRubric] = useState('');
  const [runName, setRunName] = useState('');
  const [humanTier, setHumanTier] = useState<'standard' | 'high'>('standard');
  const [status, setStatus] = useState<'idle' | 'creating' | 'done' | 'error'>('idle');
  const [result, setResult] = useState<RunResult | null>(null);
  const [error, setError] = useState('');

  async function handleCreate() {
    if (!selectedDataset || !selectedRubric || !runName) return;
    setStatus('creating');
    setError('');
    try {
      const res = await fetch(`${API_BASE}/api/runs`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: projectId,
          dataset_version_id: selectedDataset,
          rubric_version_id: selectedRubric,
          name: runName,
          human_tier: humanTier,
          sample_item_ids: [],
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json() as RunResult;
      setResult(data);
      setStatus('done');
    } catch (e) {
      setError(String(e));
      setStatus('error');
    }
  }

  return (
    <Card>
      <h2 className="text-xl font-semibold">Create evaluation run</h2>
      <p className="mt-1 text-sm text-slate-400">Select a dataset and rubric to start a hybrid evaluation pipeline.</p>

      <div className="mt-4 space-y-4">
        <div>
          <label className="block text-sm text-slate-400 mb-1">Dataset</label>
          <select
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            value={selectedDataset}
            onChange={(e) => setSelectedDataset(e.target.value)}
          >
            <option value="">Select dataset…</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>{d.name} v{d.version} ({d.itemCount} items)</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Rubric</label>
          <select
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            value={selectedRubric}
            onChange={(e) => setSelectedRubric(e.target.value)}
          >
            <option value="">Select rubric…</option>
            {rubrics.map((r) => (
              <option key={r.id} value={r.id}>{r.name} v{r.version}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Run name</label>
          <input
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            placeholder="e.g. Support quality eval — April 2026"
            value={runName}
            onChange={(e) => setRunName(e.target.value)}
          />
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Human annotator quality</label>
          <select
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
            value={humanTier}
            onChange={(e) => setHumanTier(e.target.value as 'standard' | 'high')}
          >
            <option value="standard">Standard — MTurk (broad coverage, lower cost)</option>
            <option value="high">High — Prolific (verified participants, domain experts)</option>
          </select>
          <p className="mt-1 text-xs text-slate-500">
            {humanTier === 'standard'
              ? 'Items routed to human review will be sent to MTurk workers.'
              : 'Items routed to human review will be sent to Prolific verified participants.'}
          </p>
        </div>

        <button
          className="rounded-md bg-sky-500 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-60"
          disabled={status === 'creating' || !selectedDataset || !selectedRubric || !runName}
          onClick={() => void handleCreate()}
        >
          {status === 'creating' ? 'Creating…' : 'Create run'}
        </button>

        {result && (
          <div className="rounded-lg border border-emerald-700/40 bg-emerald-500/5 p-4 text-sm text-emerald-300">
            Run created: <span className="font-medium">{result.name}</span> — ID: {result.evaluation_run_id}
          </div>
        )}
        {error && <p className="text-sm text-red-400">{error}</p>}
      </div>
    </Card>
  );
}
