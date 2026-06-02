'use client';

import { useState } from 'react';
import { Card } from '@/components/ui';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

interface Criterion {
  name: string;
  definition: string;
  objective: boolean;
  scale: string;
  anchors: string[];
  positive_example: string;
  negative_example: string;
  default_presentation_mode: string;
}

interface GeneratedRubric {
  rubric_name: string;
  criteria: Criterion[];
  guideline: {
    markdown: string;
    dos: string[];
    donts: string[];
    pitfalls: string[];
    calibration_examples: unknown[];
  };
}

export function RubricEditor({ projectId }: { projectId: string }) {
  const [taskDescription, setTaskDescription] = useState('');
  const [rubric, setRubric] = useState<GeneratedRubric | null>(null);
  const [rubricName, setRubricName] = useState('');
  const [status, setStatus] = useState<'idle' | 'generating' | 'saving' | 'done' | 'error'>('idle');
  const [error, setError] = useState('');

  async function handleGenerate() {
    if (!taskDescription.trim()) return;
    setStatus('generating');
    setError('');
    try {
      const res = await fetch(`${API_BASE}/api/rubrics/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task_description: taskDescription, dataset_field_summary: {}, sample_items: [] }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json() as { rubric: GeneratedRubric; guideline: GeneratedRubric['guideline'] };
      const generated: GeneratedRubric = {
        rubric_name: data.rubric.rubric_name,
        criteria: data.rubric.criteria,
        guideline: data.guideline,
      };
      setRubric(generated);
      setRubricName(generated.rubric_name);
    } catch (e) {
      setError(String(e));
      setStatus('error');
      return;
    }
    setStatus('idle');
  }

  async function handleSave() {
    if (!rubric) return;
    setStatus('saving');
    setError('');
    try {
      const res = await fetch(`${API_BASE}/api/rubrics`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: projectId,
          name: rubricName,
          task_description: taskDescription,
          annotation_schema: { version: 1 },
          criteria: rubric.criteria,
          guideline: rubric.guideline,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      setStatus('done');
    } catch (e) {
      setError(String(e));
      setStatus('error');
    }
  }

  function updateCriterion(index: number, field: keyof Criterion, value: unknown) {
    if (!rubric) return;
    const next = [...rubric.criteria];
    next[index] = { ...next[index], [field]: value };
    setRubric({ ...rubric, criteria: next });
  }

  return (
    <div className="space-y-6">
      <Card>
        <h2 className="text-xl font-semibold">Generate rubric</h2>
        <p className="mt-1 text-sm text-slate-400">Describe what you want evaluated. The LLM will generate criteria, scales, and annotator guidelines.</p>
        <textarea
          className="mt-4 min-h-28 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
          placeholder="e.g. Rate customer-support replies for empathy, factual accuracy, and policy compliance."
          value={taskDescription}
          onChange={(e) => setTaskDescription(e.target.value)}
        />
        <button
          className="mt-3 rounded-md bg-sky-500 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-60"
          disabled={status === 'generating' || !taskDescription.trim()}
          onClick={() => void handleGenerate()}
        >
          {status === 'generating' ? 'Generating…' : 'Generate rubric'}
        </button>
      </Card>

      {rubric && (
        <Card>
          <div className="flex items-center justify-between gap-4">
            <input
              className="flex-1 rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-lg font-semibold text-slate-100"
              value={rubricName}
              onChange={(e) => setRubricName(e.target.value)}
            />
            <button
              className="rounded-md bg-emerald-500 px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-60"
              disabled={status === 'saving'}
              onClick={() => void handleSave()}
            >
              {status === 'saving' ? 'Saving…' : 'Save rubric'}
            </button>
          </div>

          <div className="mt-6 space-y-4">
            {rubric.criteria.map((criterion, i) => (
              <div key={i} className="rounded-lg border border-slate-800 p-4 space-y-3">
                <div className="flex items-center justify-between gap-3">
                  <input
                    className="flex-1 rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm font-medium text-slate-100"
                    value={criterion.name}
                    onChange={(e) => updateCriterion(i, 'name', e.target.value)}
                  />
                  <label className="flex items-center gap-2 text-sm text-slate-300">
                    <input
                      type="checkbox"
                      checked={criterion.objective}
                      onChange={(e) => updateCriterion(i, 'objective', e.target.checked)}
                    />
                    Objective
                  </label>
                  <select
                    className="rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                    value={criterion.default_presentation_mode}
                    onChange={(e) => updateCriterion(i, 'default_presentation_mode', e.target.value)}
                  >
                    <option value="pre_fill">Pre-fill</option>
                    <option value="commit_first">Commit-first</option>
                    <option value="blind">Blind</option>
                  </select>
                </div>
                <textarea
                  className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-300"
                  rows={2}
                  value={criterion.definition}
                  onChange={(e) => updateCriterion(i, 'definition', e.target.value)}
                />
              </div>
            ))}
          </div>

          <div className="mt-6 rounded-lg border border-slate-800 p-4">
            <h3 className="font-medium text-slate-200">Annotator guidelines</h3>
            <pre className="mt-2 whitespace-pre-wrap text-xs text-slate-400">{rubric.guideline.markdown}</pre>
          </div>
        </Card>
      )}

      {status === 'done' && <p className="text-sm text-emerald-300">Rubric saved successfully.</p>}
      {error && <p className="text-sm text-red-400">{error}</p>}
    </div>
  );
}
