import { DemoProject } from '@/lib/schemas/demo';
import { Card } from '@/components/ui';

function modeCopy(mode: 'pre_fill' | 'commit_first' | 'blind') {
  if (mode === 'pre_fill') {
    return 'LLM answer shown first. Accepting requires a written rationale.';
  }
  if (mode === 'commit_first') {
    return 'Human answers first, then the LLM suggestion is revealed for optional revision.';
  }
  return 'LLM suggestion hidden. This item stays blind for calibration and drift monitoring.';
}

export function AnnotationPreview({ project }: { project: DemoProject }) {
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 px-6 py-10">
      <div>
        <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Annotation preview</p>
        <h1 className="text-4xl font-semibold">Guarded Pre-Fill modes</h1>
        <p className="mt-2 text-slate-400">Preview how standard and premium human-review cohorts interact with LLM suggestions.</p>
      </div>
      <div className="grid gap-4">
        {project.annotationPreview.map((criterion) => (
          <Card key={criterion.criterionId}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">{criterion.criterionName}</h2>
                <p className="text-sm text-slate-400">Mode: {criterion.presentationMode.replace('_', ' ')}</p>
                <p className="mt-2 text-sm text-slate-500">{modeCopy(criterion.presentationMode)}</p>
              </div>
              <div className="text-right text-sm text-slate-400">
                <p>LLM confidence: {criterion.llmConfidence ?? 'hidden'}</p>
                <p>Time: {criterion.timeMs}ms</p>
              </div>
            </div>
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              <div className="rounded-lg border border-slate-800 p-4">
                <p className="text-sm text-slate-400">Suggested score</p>
                <p className="mt-2 text-xl font-medium">{criterion.llmSuggestedScore ?? 'Hidden until after human review'}</p>
              </div>
              <div className="rounded-lg border border-slate-800 p-4">
                <p className="text-sm text-slate-400">Human final score</p>
                <p className="mt-2 text-xl font-medium">{criterion.humanFinalScore ?? 'Pending'}</p>
              </div>
            </div>
            {criterion.presentationMode === 'commit_first' ? (
              <div className="mt-4 rounded-lg border border-amber-700/40 bg-amber-500/5 p-4 text-sm text-amber-100">
                <p className="font-medium">Commit-first capture</p>
                <p className="mt-2">Initial score: {criterion.humanInitialScore ?? 'Not provided'} → final score: {criterion.humanFinalScore ?? 'Pending'}</p>
              </div>
            ) : null}
            {criterion.presentationMode === 'pre_fill' ? (
              <div className="mt-4 rounded-lg border border-sky-700/40 bg-sky-500/5 p-4 text-sm text-sky-100">
                <p className="font-medium">Accepting the suggestion requires a rationale of at least 10 characters.</p>
                <p className="mt-2">Rationale preview: {criterion.acceptRationale ?? 'Required on confirm.'}</p>
              </div>
            ) : null}
            {criterion.presentationMode === 'blind' ? (
              <div className="mt-4 rounded-lg border border-emerald-700/40 bg-emerald-500/5 p-4 text-sm text-emerald-100">
                <p className="font-medium">Blind control item</p>
                <p className="mt-2">Used to monitor automation-bias drift against pre-filled cohorts.</p>
              </div>
            ) : null}
          </Card>
        ))}
      </div>
    </div>
  );
}
