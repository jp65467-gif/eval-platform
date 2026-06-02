'use client';

import { useEffect, useRef, useState } from 'react';
import { Card } from '@/components/ui';
import { AnnotationTask, submitAnnotationTask } from '@/lib/api/annotation';

const STORAGE_KEY = (token: string) => `eval_annotation_${token}`;
const FAST_CONFIRM_MS = 2000;

type CriterionState = AnnotationTask['criteria'][number] & {
  _startMs?: number;
};

function ScoreInput({
  scale,
  value,
  onChange,
  disabled,
}: {
  scale?: string;
  value: string;
  onChange: (v: string) => void;
  disabled?: boolean;
}) {
  if (scale === 'binary') {
    return (
      <div className="flex gap-3 mt-2">
        {['True', 'False'].map((opt) => (
          <button
            key={opt}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt)}
            className={`rounded-md border px-4 py-2 text-sm font-medium transition-colors ${
              value === opt
                ? 'border-sky-500 bg-sky-500/20 text-sky-200'
                : 'border-slate-700 text-slate-300 hover:border-slate-500'
            } disabled:opacity-50`}
          >
            {opt}
          </button>
        ))}
      </div>
    );
  }

  if (scale?.startsWith('ordinal')) {
    const parts = scale.split('_');
    const lo = parseInt(parts[1] ?? '1', 10);
    const hi = parseInt(parts[2] ?? '5', 10);
    const options = Array.from({ length: hi - lo + 1 }, (_, i) => String(lo + i));
    return (
      <div className="flex gap-2 mt-2 flex-wrap">
        {options.map((opt) => (
          <button
            key={opt}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt)}
            className={`h-10 w-10 rounded-md border text-sm font-semibold transition-colors ${
              value === opt
                ? 'border-sky-500 bg-sky-500/20 text-sky-200'
                : 'border-slate-700 text-slate-300 hover:border-slate-500'
            } disabled:opacity-50`}
          >
            {opt}
          </button>
        ))}
      </div>
    );
  }

  if (scale === 'pairwise_preference') {
    return (
      <div className="flex gap-3 mt-2">
        {['A', 'B', 'Tie'].map((opt) => (
          <button
            key={opt}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt)}
            className={`rounded-md border px-4 py-2 text-sm font-medium transition-colors ${
              value === opt
                ? 'border-sky-500 bg-sky-500/20 text-sky-200'
                : 'border-slate-700 text-slate-300 hover:border-slate-500'
            } disabled:opacity-50`}
          >
            {opt === 'A' ? 'Prefer A' : opt === 'B' ? 'Prefer B' : 'Tie'}
          </button>
        ))}
      </div>
    );
  }

  // Free text / fallback
  return (
    <input
      className="mt-2 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 disabled:opacity-50"
      value={value}
      disabled={disabled}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}

function CriterionCard({
  criterion,
  index,
  onUpdate,
}: {
  criterion: CriterionState;
  index: number;
  onUpdate: (index: number, updates: Partial<CriterionState>) => void;
}) {
  const mode = criterion.presentationMode;
  const scale = (criterion as Record<string, unknown>).scale as string | undefined;
  const [llmRevealed, setLlmRevealed] = useState(mode === 'pre_fill');
  const rationaleLen = (criterion.acceptRationale ?? '').length;
  const rationaleValid = rationaleLen >= 10;

  return (
    <Card>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold">{criterion.criterionName}</h2>
          <p className="text-sm text-slate-400">
            Mode: <span className="text-slate-300">{mode.replace(/_/g, ' ')}</span>
            {criterion.llmConfidence != null && mode !== 'blind' && (
              <span className="ml-3 text-slate-500">LLM confidence: {(criterion.llmConfidence * 100).toFixed(0)}%</span>
            )}
          </p>
        </div>
        <div className="text-right text-xs text-slate-500">
          <p>Time: {Math.round((criterion.timeMs ?? 0) / 1000)}s</p>
          {criterion.timeMs != null && criterion.timeMs < FAST_CONFIRM_MS && mode === 'pre_fill' && !criterion.edited && (
            <p className="text-amber-400">Fast confirm flagged</p>
          )}
        </div>
      </div>

      {/* commit_first: human scores first */}
      {mode === 'commit_first' && (
        <div className="mt-4">
          <p className="text-sm font-medium text-amber-200">Your initial score (before seeing LLM suggestion)</p>
          <ScoreInput
            scale={scale}
            value={criterion.humanInitialScore ?? ''}
            onChange={(v) => onUpdate(index, { humanInitialScore: v })}
            disabled={llmRevealed}
          />
          {!llmRevealed && (
            <button
              className="mt-3 rounded-md border border-amber-700/50 bg-amber-500/10 px-4 py-2 text-sm text-amber-200 hover:bg-amber-500/20"
              onClick={() => setLlmRevealed(true)}
            >
              Reveal LLM suggestion
            </button>
          )}
        </div>
      )}

      {/* LLM suggestion (pre_fill always shown; commit_first after reveal) */}
      {(mode === 'pre_fill' || (mode === 'commit_first' && llmRevealed)) && criterion.llmSuggestedScore != null && (
        <div className="mt-4 rounded-lg border border-sky-700/40 bg-sky-500/5 p-4">
          <p className="text-sm font-medium text-sky-300">LLM suggestion: {criterion.llmSuggestedScore}</p>
        </div>
      )}

      {/* blind: no LLM shown */}
      {mode === 'blind' && (
        <div className="mt-4 rounded-lg border border-slate-700 bg-slate-900/50 p-4 text-sm text-slate-500">
          LLM suggestion hidden — score independently.
        </div>
      )}

      {/* Final score */}
      <div className="mt-4">
        <p className="text-sm font-medium text-slate-200">
          {mode === 'commit_first' && llmRevealed ? 'Update your score (optional)' : 'Your score'}
        </p>
        <ScoreInput
          scale={scale}
          value={criterion.humanFinalScore ?? ''}
          onChange={(v) =>
            onUpdate(index, {
              humanFinalScore: v,
              edited: v !== criterion.llmSuggestedScore,
            })
          }
        />
      </div>

      {/* Free-text justification */}
      <div className="mt-4">
        <p className="text-sm font-medium text-slate-400">Justification (optional)</p>
        <textarea
          className="mt-2 min-h-16 w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-300"
          placeholder="Explain your reasoning…"
          value={(criterion as Record<string, unknown>).justification as string ?? ''}
          onChange={(e) => onUpdate(index, { justification: e.target.value } as Partial<CriterionState>)}
        />
      </div>

      {/* pre_fill: rationale required to accept */}
      {mode === 'pre_fill' && (
        <div className="mt-4">
          <p className="text-sm font-medium text-sky-300">
            Accept rationale{' '}
            <span className={rationaleValid ? 'text-emerald-400' : 'text-amber-400'}>
              ({rationaleLen}/10 chars min)
            </span>
          </p>
          <textarea
            className={`mt-2 min-h-20 w-full rounded-md border px-3 py-2 text-sm ${
              rationaleValid
                ? 'border-sky-700/50 bg-sky-500/5 text-sky-100'
                : 'border-amber-700/50 bg-amber-500/5 text-amber-100'
            }`}
            placeholder="Why do you agree with the LLM suggestion? (min 10 characters)"
            value={criterion.acceptRationale ?? ''}
            onChange={(e) => onUpdate(index, { acceptRationale: e.target.value })}
          />
        </div>
      )}
    </Card>
  );
}

export function AnnotationWorkbench({ task }: { task: AnnotationTask }) {
  const startRef = useRef<number>(Date.now());
  const criterionStartRef = useRef<Record<string, number>>({});

  const [criteria, setCriteria] = useState<CriterionState[]>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem(STORAGE_KEY(task.task_token));
      if (saved) {
        try {
          return JSON.parse(saved) as CriterionState[];
        } catch {}
      }
    }
    return task.criteria.map((c) => ({ ...c, _startMs: Date.now() }));
  });

  const [submitted, setSubmitted] = useState(task.submitted);
  const [submitting, setSubmitting] = useState(false);
  const [attentionPassed, setAttentionPassed] = useState<boolean | null>(null);

  // Auto-save to localStorage on every change
  useEffect(() => {
    if (typeof window !== 'undefined' && !submitted) {
      localStorage.setItem(STORAGE_KEY(task.task_token), JSON.stringify(criteria));
    }
  }, [criteria, task.task_token, submitted]);

  // Track time per criterion on first interaction
  function handleUpdate(index: number, updates: Partial<CriterionState>) {
    setCriteria((prev) => {
      const next = [...prev];
      const now = Date.now();
      const key = String(index);
      if (!criterionStartRef.current[key]) {
        criterionStartRef.current[key] = now;
      }
      const elapsed = now - (criterionStartRef.current[key] ?? now);
      next[index] = { ...next[index], ...updates, timeMs: elapsed };
      return next;
    });
  }

  // Validate pre_fill rationale ≥10 chars
  function validate(): string | null {
    for (const c of criteria) {
      if (c.presentationMode === 'pre_fill' && c.humanFinalScore === c.llmSuggestedScore) {
        if ((c.acceptRationale ?? '').length < 10) {
          return `"${c.criterionName}": rationale must be at least 10 characters to accept the LLM suggestion.`;
        }
      }
    }
    return null;
  }

  async function handleSubmit() {
    const err = validate();
    if (err) {
      alert(err);
      return;
    }
    setSubmitting(true);
    try {
      await submitAnnotationTask(task.task_token, criteria);
      setSubmitted(true);
      if (typeof window !== 'undefined') {
        localStorage.removeItem(STORAGE_KEY(task.task_token));
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-10">
      {/* Item + guidelines */}
      <div className="grid gap-6 lg:grid-cols-[0.95fr_1.05fr]">
        <Card>
          <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Task item</p>
          <h1 className="mt-2 text-2xl font-semibold">{task.item.id}</h1>
          <div className="mt-4 space-y-4 text-sm text-slate-300">
            <div>
              <p className="font-medium text-slate-100">Input</p>
              <p className="mt-1 rounded-md bg-slate-900 p-3">{task.item.input}</p>
            </div>
            <div>
              <p className="font-medium text-slate-100">Output</p>
              <p className="mt-1 rounded-md bg-slate-900 p-3">{task.item.output}</p>
            </div>
            {task.item.reference && (
              <div>
                <p className="font-medium text-slate-100">Reference</p>
                <p className="mt-1 rounded-md bg-slate-900 p-3 text-slate-400">{task.item.reference}</p>
              </div>
            )}
          </div>
        </Card>

        <Card>
          <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Guidelines</p>
          <div className="mt-3 whitespace-pre-line text-sm text-slate-300">{task.guideline.markdown}</div>
          {task.guideline.dos?.length > 0 && (
            <div className="mt-4">
              <p className="text-xs font-semibold uppercase text-emerald-400">Do</p>
              <ul className="mt-1 space-y-1 text-sm text-slate-300">
                {task.guideline.dos.map((d, i) => <li key={i} className="flex gap-2"><span className="text-emerald-500">✓</span>{d}</li>)}
              </ul>
            </div>
          )}
          {task.guideline.donts?.length > 0 && (
            <div className="mt-4">
              <p className="text-xs font-semibold uppercase text-red-400">Don&apos;t</p>
              <ul className="mt-1 space-y-1 text-sm text-slate-300">
                {task.guideline.donts.map((d, i) => <li key={i} className="flex gap-2"><span className="text-red-500">✗</span>{d}</li>)}
              </ul>
            </div>
          )}
        </Card>
      </div>

      {/* Criteria */}
      {criteria.map((criterion, index) => (
        <CriterionCard
          key={criterion.criterionId}
          criterion={criterion}
          index={index}
          onUpdate={handleUpdate}
        />
      ))}

      {/* Submit */}
      <div className="flex items-center justify-between gap-4 rounded-lg border border-slate-800 bg-slate-900/50 p-4">
        <p className="text-sm text-slate-400">
          {submitted
            ? 'Submission saved. Thank you!'
            : 'Review all criteria before submitting.'}
        </p>
        <button
          className="rounded-md bg-sky-500 px-6 py-2 font-medium text-slate-950 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={submitting || submitted}
          onClick={() => void handleSubmit()}
        >
          {submitting ? 'Submitting…' : submitted ? 'Submitted' : 'Submit annotation'}
        </button>
      </div>
    </div>
  );
}
