'use client';

import { useState } from 'react';
import { Card, MetricCard } from '@/components/ui';
import { DemoProject } from '@/lib/schemas/demo';

type RunSummary = { id: string; name: string; status: string };

function AgreementMatrix({ judgements }: { judgements: DemoProject['judgements'] }) {
  const criteria = judgements[0]?.judgement.criteria.map((c) => c.criterion_name) ?? [];
  if (!criteria.length) return null;

  return (
    <Card>
      <h2 className="text-xl font-semibold">Human vs LLM agreement matrix</h2>
      <p className="mt-1 text-sm text-slate-400">Per-criterion confidence and routing decisions across all items.</p>
      <div className="mt-4 overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-800 text-sm">
          <thead className="bg-slate-950/80 text-left text-slate-400">
            <tr>
              <th className="px-4 py-3">Item</th>
              {criteria.map((c) => (
                <th key={c} className="px-4 py-3">{c}</th>
              ))}
              <th className="px-4 py-3">Overall conf.</th>
              <th className="px-4 py-3">Routing</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {judgements.map((entry) => (
              <tr key={entry.item_id}>
                <td className="px-4 py-3 font-mono text-xs text-slate-400">{entry.item_id}</td>
                {criteria.map((cname) => {
                  const c = entry.judgement.criteria.find((x) => x.criterion_name === cname);
                  const conf = c?.confidence ?? 0;
                  return (
                    <td key={cname} className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-16 rounded-full bg-slate-800">
                          <div
                            className={`h-2 rounded-full ${conf >= 0.85 ? 'bg-emerald-500' : conf >= 0.7 ? 'bg-amber-500' : 'bg-red-500'}`}
                            style={{ width: `${Math.round(conf * 100)}%` }}
                          />
                        </div>
                        <span className="text-xs text-slate-400">{(conf * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                  );
                })}
                <td className="px-4 py-3 text-sm">
                  {(entry.judgement.overall_confidence * 100).toFixed(0)}%
                </td>
                <td className="px-4 py-3">
                  <span className={`rounded-full px-2 py-1 text-xs ${entry.routing.route_to_human ? 'bg-sky-500/10 text-sky-300' : 'bg-emerald-500/10 text-emerald-300'}`}>
                    {entry.routing.route_to_human ? 'Human' : 'LLM only'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function ScoreDistribution({ judgements }: { judgements: DemoProject['judgements'] }) {
  const criteria = judgements[0]?.judgement.criteria.map((c) => c.criterion_name) ?? [];
  const [selected, setSelected] = useState(criteria[0] ?? '');

  const scores = judgements
    .flatMap((e) => e.judgement.criteria)
    .filter((c) => c.criterion_name === selected)
    .map((c) => String(c.score));

  const counts: Record<string, number> = {};
  for (const s of scores) counts[s] = (counts[s] ?? 0) + 1;
  const max = Math.max(...Object.values(counts), 1);

  return (
    <Card>
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-xl font-semibold">Score distribution</h2>
        <select
          className="rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-100"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
        >
          {criteria.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
      </div>
      <div className="mt-4 flex items-end gap-3 h-32">
        {Object.entries(counts).sort(([a], [b]) => a.localeCompare(b)).map(([label, count]) => (
          <div key={label} className="flex flex-1 flex-col items-center gap-1">
            <span className="text-xs text-slate-400">{count}</span>
            <div
              className="w-full rounded-t bg-sky-500/60"
              style={{ height: `${Math.round((count / max) * 100)}%`, minHeight: 4 }}
            />
            <span className="text-xs text-slate-300">{label}</span>
          </div>
        ))}
        {Object.keys(counts).length === 0 && (
          <p className="text-sm text-slate-500">No scores yet.</p>
        )}
      </div>
    </Card>
  );
}

function WorstExamplesBrowser({ judgements, items }: { judgements: DemoProject['judgements']; items: DemoProject['items'] }) {
  const [selected, setSelected] = useState<string | null>(null);

  const sorted = [...judgements].sort(
    (a, b) => a.judgement.overall_confidence - b.judgement.overall_confidence,
  );

  const selectedEntry = sorted.find((e) => e.item_id === selected);
  const selectedItem = items.find((it) => it.id === selected);

  return (
    <Card>
      <h2 className="text-xl font-semibold">Worst examples browser</h2>
      <p className="mt-1 text-sm text-slate-400">Items sorted by lowest LLM confidence. Click to inspect.</p>
      <div className="mt-4 grid gap-4 lg:grid-cols-[1fr_1.5fr]">
        <div className="space-y-2">
          {sorted.map((entry) => (
            <button
              key={entry.item_id}
              onClick={() => setSelected(entry.item_id === selected ? null : entry.item_id)}
              className={`w-full rounded-lg border p-3 text-left text-sm transition-colors ${
                selected === entry.item_id
                  ? 'border-sky-500 bg-sky-500/10'
                  : 'border-slate-800 hover:border-slate-600'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs text-slate-400">{entry.item_id}</span>
                <span className={`text-xs ${entry.judgement.overall_confidence < 0.75 ? 'text-red-400' : 'text-amber-400'}`}>
                  {(entry.judgement.overall_confidence * 100).toFixed(0)}% conf
                </span>
              </div>
              <p className="mt-1 truncate text-slate-300">{entry.judgement.summary}</p>
            </button>
          ))}
        </div>

        {selectedEntry && selectedItem && (
          <div className="space-y-3 rounded-lg border border-slate-800 p-4 text-sm">
            <div>
              <p className="font-medium text-slate-200">Input</p>
              <p className="mt-1 text-slate-400">{selectedItem.input}</p>
            </div>
            <div>
              <p className="font-medium text-slate-200">Output</p>
              <p className="mt-1 text-slate-400">{selectedItem.output}</p>
            </div>
            <div>
              <p className="font-medium text-slate-200">LLM scores</p>
              <div className="mt-2 space-y-1">
                {selectedEntry.judgement.criteria.map((c) => (
                  <div key={c.criterion_name} className="flex items-center justify-between rounded-md bg-slate-900 px-3 py-2">
                    <span className="text-slate-300">{c.criterion_name}</span>
                    <div className="flex items-center gap-3">
                      <span className="font-medium text-slate-100">{String(c.score)}</span>
                      <span className="text-xs text-slate-500">{(c.confidence * 100).toFixed(0)}% conf</span>
                      {c.failed && <span className="rounded-full bg-red-500/20 px-2 py-0.5 text-xs text-red-300">failed</span>}
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <p className="font-medium text-slate-200">Routing reasons</p>
              <div className="mt-1 flex flex-wrap gap-2">
                {selectedEntry.routing.routing_reasons.map((r) => (
                  <span key={r} className="rounded-full border border-slate-700 px-2 py-0.5 text-xs text-slate-400">{r}</span>
                ))}
              </div>
            </div>
          </div>
        )}
        {!selectedEntry && (
          <div className="flex items-center justify-center rounded-lg border border-slate-800 p-8 text-sm text-slate-500">
            Select an item to inspect
          </div>
        )}
      </div>
    </Card>
  );
}

function AnnotatorQuality({ metrics }: { metrics: DemoProject['metrics'] }) {
  return (
    <Card>
      <h2 className="text-xl font-semibold">Annotator quality signals</h2>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg border border-slate-800 p-4">
          <p className="text-sm text-slate-400">Pre-fill vs blind KL drift</p>
          <p className={`mt-2 text-2xl font-semibold ${metrics.prefillBlindDrift > 0.05 ? 'text-amber-400' : 'text-emerald-400'}`}>
            {metrics.prefillBlindDrift.toFixed(3)}
          </p>
          <p className="mt-1 text-xs text-slate-500">Threshold: 0.05</p>
        </div>
        <div className="rounded-lg border border-slate-800 p-4">
          <p className="text-sm text-slate-400">Edit rate floor alert</p>
          <p className={`mt-2 text-2xl font-semibold ${metrics.editRateFloorAlert ? 'text-amber-400' : 'text-emerald-400'}`}>
            {metrics.editRateFloorAlert ? 'Active' : 'OK'}
          </p>
          <p className="mt-1 text-xs text-slate-500">Flags annotators with &lt;5% edit rate</p>
        </div>
        <div className="rounded-lg border border-slate-800 p-4">
          <p className="text-sm text-slate-400">Cohen&apos;s κ</p>
          <p className="mt-2 text-2xl font-semibold">{metrics.cohenKappa.toFixed(2)}</p>
        </div>
        <div className="rounded-lg border border-slate-800 p-4">
          <p className="text-sm text-slate-400">Spearman ρ (H vs LLM)</p>
          <p className="mt-2 text-2xl font-semibold">{metrics.spearman.toFixed(2)}</p>
        </div>
      </div>
    </Card>
  );
}

export function DashboardView({
  project,
}: {
  project: DemoProject & { persistentRuns?: RunSummary[] };
}) {
  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6 px-6 py-10">
      <div className="flex items-end justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.2em] text-sky-400">Workspace demo</p>
          <h1 className="text-4xl font-semibold">{project.projectName}</h1>
          <p className="mt-2 text-slate-400">Dataset management, metrics, routing, and annotation calibration.</p>
        </div>
      </div>

      {/* Top metrics */}
      <section className="grid gap-4 md:grid-cols-4">
        <MetricCard label="Items" value={String(project.runSummary.totalItems)} hint={project.datasetName} />
        <MetricCard label="LLM only" value={String(project.runSummary.llmOnlyItems)} hint="Kept machine-only" />
        <MetricCard label="Human routed" value={String(project.runSummary.humanRoutedItems)} hint="Calibration + flagged" />
        <MetricCard
          label="Agreement"
          value={`${Math.round(project.runSummary.agreement * 100)}%`}
          hint={project.runSummary.automationBiasAlert ? '⚠ Bias alert active' : 'Bias within threshold'}
        />
      </section>

      {/* Dataset inventory + tier mix */}
      <section className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-semibold">Dataset inventory</h2>
              <p className="text-sm text-slate-400">Versioned datasets with sampling strategies.</p>
            </div>
            <span className="rounded-full border border-emerald-700/60 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300">Versioned</span>
          </div>
          <div className="mt-4 overflow-hidden rounded-lg border border-slate-800">
            <table className="min-w-full divide-y divide-slate-800 text-sm">
              <thead className="bg-slate-950/80 text-left text-slate-400">
                <tr>
                  <th className="px-4 py-3">Dataset</th>
                  <th className="px-4 py-3">Ver.</th>
                  <th className="px-4 py-3">Items</th>
                  <th className="px-4 py-3">Sampling</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {project.datasets.map((dataset) => (
                  <tr key={dataset.id}>
                    <td className="px-4 py-3">{dataset.name}</td>
                    <td className="px-4 py-3">v{dataset.version}</td>
                    <td className="px-4 py-3">{dataset.itemCount}</td>
                    <td className="px-4 py-3">{dataset.sampling}</td>
                    <td className={`px-4 py-3 ${dataset.status === 'Ready' ? 'text-emerald-300' : 'text-amber-300'}`}>{dataset.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <h2 className="text-xl font-semibold">Human review tier mix</h2>
          <p className="mt-1 text-sm text-slate-400">Standard = MTurk · High = Prolific</p>
          <div className="mt-4 space-y-3 text-sm">
            <div className="rounded-lg border border-slate-800 p-4">
              <div className="flex items-center justify-between">
                <span className="font-medium">Standard quality</span>
                <span className="text-slate-400">MTurk — broad coverage</span>
              </div>
            </div>
            <div className="rounded-lg border border-sky-700/40 bg-sky-500/5 p-4">
              <div className="flex items-center justify-between">
                <span className="font-medium">High quality</span>
                <span className="text-sky-300">Prolific — verified experts</span>
              </div>
            </div>
          </div>
        </Card>
      </section>

      {/* Criterion config + insight */}
      <section className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <h2 className="text-xl font-semibold">Criterion configuration</h2>
          <div className="mt-4 space-y-3">
            {project.criteria.map((criterion) => (
              <div key={criterion.id} className="rounded-lg border border-slate-800 p-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <p className="font-medium">{criterion.name}</p>
                    <p className="text-sm text-slate-400">
                      {criterion.objective ? 'Objective' : 'Subjective'} · {criterion.scale}
                    </p>
                  </div>
                  <span className="rounded-full border border-slate-700 px-3 py-1 text-xs text-slate-300">
                    {criterion.defaultMode.replace(/_/g, ' ')}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <h2 className="text-xl font-semibold">Insight summary</h2>
          <p className="mt-4 whitespace-pre-line text-sm leading-6 text-slate-300">{project.insightReport}</p>
        </Card>
      </section>

      {/* IRR metrics */}
      <section className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-xl font-semibold">Evaluation metrics</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-800 p-4">
              <p className="text-sm text-slate-400">Krippendorff α (IRR)</p>
              <p className="mt-2 text-2xl font-semibold">{project.metrics.interRaterReliability.toFixed(2)}</p>
              <p className="mt-1 text-xs text-slate-500">95% CI ±0.04</p>
            </div>
            <div className="rounded-lg border border-slate-800 p-4">
              <p className="text-sm text-slate-400">Spearman ρ</p>
              <p className="mt-2 text-2xl font-semibold">{project.metrics.spearman.toFixed(2)}</p>
            </div>
            <div className="rounded-lg border border-slate-800 p-4">
              <p className="text-sm text-slate-400">Cohen&apos;s κ</p>
              <p className="mt-2 text-2xl font-semibold">{project.metrics.cohenKappa.toFixed(2)}</p>
            </div>
            <div className="rounded-lg border border-slate-800 p-4">
              <p className="text-sm text-slate-400">Pre-fill vs blind KL</p>
              <p className={`mt-2 text-2xl font-semibold ${project.metrics.prefillBlindDrift > 0.05 ? 'text-amber-400' : 'text-emerald-400'}`}>
                {project.metrics.prefillBlindDrift.toFixed(3)}
              </p>
            </div>
          </div>
        </Card>

        <ScoreDistribution judgements={project.judgements} />
      </section>

      {/* Agreement matrix */}
      <AgreementMatrix judgements={project.judgements} />

      {/* Annotator quality */}
      <AnnotatorQuality metrics={project.metrics} />

      {/* Worst examples browser */}
      <WorstExamplesBrowser judgements={project.judgements} items={project.items} />

      {/* Recent judgements */}
      <Card>
        <h2 className="text-xl font-semibold">Recent judgements</h2>
        <div className="mt-4 space-y-3">
          {project.judgements.map((entry) => (
            <div key={entry.item_id} className="rounded-lg border border-slate-800 p-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="font-medium">{entry.item_id}</p>
                  <p className="mt-1 text-sm text-slate-400">{entry.judgement.summary}</p>
                </div>
                <span className={`rounded-full px-3 py-1 text-xs ${entry.routing.route_to_human ? 'border border-sky-700/40 bg-sky-500/10 text-sky-300' : 'border border-emerald-700/40 bg-emerald-500/10 text-emerald-300'}`}>
                  {entry.routing.route_to_human ? `${entry.routing.human_review_tier} human review` : 'LLM only'}
                </span>
              </div>
              <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-300">
                {entry.routing.routing_reasons.map((reason) => (
                  <span key={reason} className="rounded-full border border-slate-700 px-3 py-1">{reason}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
